#!/usr/bin/env python3
"""Stripe の Checkout Session ID を受け取り、診断PDFを作成して購入者にメール送付する。
使い方: python run_order.py cs_xxx   （環境変数は tools/beacon/README.md 参照）
冪等: PaymentIntent の metadata.beacon_delivered が付いている注文は再送しない。"""
import os, sys, tempfile, requests
import places, report, mail

STRIPE = "https://api.stripe.com/v1"
auth = lambda: (os.environ["STRIPE_SECRET_KEY"], "")

def field(session, *needles):
    """カスタムフィールドをラベル文字列で特定（日本語ラベルだと key が自動生成で不明なため）。"""
    for f in session.get("custom_fields", []):
        label = ((f.get("label") or {}).get("custom") or "")
        if any(n in label for n in needles) and f.get("text"):
            return (f["text"].get("value") or "").strip()
    return ""

def main(session_id):
    s = requests.get(f"{STRIPE}/checkout/sessions/{session_id}", auth=auth(), timeout=30).json()
    if s.get("payment_status") != "paid":
        print("not paid; skip"); return
    pi = s["payment_intent"]
    pi_obj = requests.get(f"{STRIPE}/payment_intents/{pi}", auth=auth(), timeout=30).json()
    if pi_obj.get("metadata", {}).get("beacon_delivered"):
        print("already delivered; skip"); return
    email = (s.get("customer_details") or {}).get("email")
    name, addr, comp = field(s, "店舗名"), field(s, "住所"), field(s, "競合")
    try:
        target = places.find(f"{name} {addr}")
        if not target: raise RuntimeError("対象店を特定できませんでした")
        types = [target["primaryType"]] if target.get("primaryType") else target.get("types", [])[:1]
        peers = places.nearby(target["location"], types, exclude_ids=[target["id"]])
        specified = []
        if comp:
            c = places.find(f"{comp} {addr}")
            if c and c["id"] != target["id"] and c["id"] not in {p["id"] for p in peers}:
                peers.append(c); specified.append(c["id"])
            elif c: specified.append(c["id"])
        ctx = report.build(target, peers, set(specified))
        with tempfile.TemporaryDirectory() as d:
            pdf = report.render_pdf(ctx, os.path.join(d, "Beacon診断レポート.pdf"))
            mail.send(email, "【ミチシルベ Beacon】近隣競合比較レポートをお届けします",
                      f"{name} 様\n\nご注文ありがとうございます。近隣競合比較レポート（PDF）を添付します。\n"
                      "本レポートは Google マップの公開データに基づく自動診断で、取得時点の情報です。\n\n"
                      "グッドネイバーカマクラ合同会社\nhttps://www.gn-kamakura.com/michishirube/\n", pdf)
        requests.post(f"{STRIPE}/payment_intents/{pi}", auth=auth(), data={"metadata[beacon_delivered]": "1"}, timeout=30).raise_for_status()
        print("delivered", session_id)
    except Exception as e:  # 特定失敗・API障害は購入者に誤送信せず、運営者に通知
        mail.alert_owner(f"納品失敗 {session_id}", f"購入者: {email}\n店名: {name}\n住所: {addr}\n指定競合: {comp}\n理由: {e}")
        raise

if __name__ == "__main__":
    main(sys.argv[1])
