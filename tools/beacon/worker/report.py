"""比較ロジック＋PDF生成。サンプルレポート(beacon-sample-report.pdf)の構成に準拠。"""
import datetime, pathlib
from jinja2 import Environment, FileSystemLoader, select_autoescape

env = Environment(loader=FileSystemLoader(pathlib.Path(__file__).parent / "templates"), autoescape=select_autoescape(["j2"]))

def _has_hours(p):
    h = p.get("regularOpeningHours", {}).get("periods", [])
    return len({x.get("open", {}).get("day") for x in h}) >= 7

CHECKS = [
    ("営業時間（全曜日を掲載）", _has_hours),
    ("価格帯", lambda p: bool(p.get("priceRange") or p.get("priceLevel"))),
    ("電話番号", lambda p: bool(p.get("nationalPhoneNumber"))),
    ("ウェブサイト", lambda p: bool(p.get("websiteUri"))),
    ("クレジットカード対応の表示", lambda p: bool(p.get("paymentOptions", {}).get("acceptsCreditCards") is not None)),
    ("バリアフリー対応（車椅子対応入口）の表示", lambda p: "wheelchairAccessibleEntrance" in p.get("accessibilityOptions", {})),
]

def _name(p): return p.get("displayName", {}).get("text", "(名称不明)")

def build(target, peers, specified_ids, today=None):
    """target: 対象店 place, peers: 近隣店(指定店を含む) place のリスト"""
    today = today or datetime.date.today()
    everyone = [target] + peers
    rated = [p for p in everyone if p.get("userRatingCount")]
    avg = round(sum(p["rating"] for p in rated if p.get("rating")) / max(1, len([p for p in rated if p.get("rating")])), 2) if rated else None
    peer_avg = None
    pr = [p["rating"] for p in peers if p.get("rating")]
    if pr: peer_avg = round(sum(pr) / len(pr), 2)
    rows = [{"name": _name(p), "kind": "対象店" if p is target else ("ご指定" if p["id"] in specified_ids else "自動抽出"),
             "rating": p.get("rating", "—"), "count": p.get("userRatingCount", 0), "url": p.get("googleMapsUri", "")} for p in everyone]
    checks = []
    for label, fn in CHECKS:
        mine = fn(target); n = sum(1 for p in peers if fn(p))
        checks.append({"label": label, "mine": "掲載あり" if mine else "未掲載", "peers": f"{n}/{len(peers)} 店",
                       "verdict": "改善余地あり" if (not mine and peers and n * 2 >= len(peers)) else "問題なし"})
    rk_rating = 1 + sum(1 for p in peers if (p.get("rating") or 0) > (target.get("rating") or 0))
    rk_count = 1 + sum(1 for p in peers if (p.get("userRatingCount") or 0) > (target.get("userRatingCount") or 0))
    total = len(everyone)
    def tone(rank): return "上位" if rank <= max(1, total // 3) else ("中位" if rank <= (2 * total) // 3 else "下位")
    summary = (f"評価スコアは近隣{total}店中{rk_rating}位（{tone(rk_rating)}）、"
               f"レビュー件数は近隣{total}店中{rk_count}位（{tone(rk_count)}）です。"
               + (f"近隣平均の評価は{peer_avg}で、貴店は{target.get('rating', '—')}です。" if peer_avg else ""))
    return dict(store=_name(target), date=f"{today.year} 年 {today.month} 月 {today.day} 日", radius=500,
                target=target, rows=rows, checks=checks, summary=summary, peer_avg=peer_avg,
                n_specified=sum(1 for p in peers if p["id"] in specified_ids), n_auto=sum(1 for p in peers if p["id"] not in specified_ids))

def render_pdf(ctx, out_path):
    from weasyprint import HTML
    html = env.get_template("report.html.j2").render(**ctx)
    HTML(string=html).write_pdf(out_path)
    return out_path
