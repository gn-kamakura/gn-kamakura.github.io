#!/usr/bin/env python3
"""業種×地域LP生成。リポジトリルートで実行: python tools/beacon/gen_lp.py"""
import json, pathlib, re, datetime
from jinja2 import Environment, FileSystemLoader, select_autoescape
import config as C

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "michishirube" / "beacon"
env = Environment(loader=FileSystemLoader(pathlib.Path(__file__).parent / "templates"),
                  autoescape=select_autoescape(["j2"]))

def href(a, i): return f"{C.BASE_PATH}/{a['slug']}-{i['slug']}/"

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    lp, hub = env.get_template("lp.html.j2"), env.get_template("hub.html.j2")
    today = datetime.date.today().isoformat()
    indexed_urls = []
    for a in C.AREAS:
        for i in C.INDUSTRIES:
            indexed = a["slug"] in C.INDEXED_AREAS
            d = OUT / f"{a['slug']}-{i['slug']}"
            d.mkdir(exist_ok=True)
            faqs = [(f"{a['name']}の{i['name']}でも申し込めますか？",
                     f"はい。{a['name']}周辺の{i['name']}が対象です。Googleマップに登録されている店舗であれば、店舗名と住所をご入力ください。")] + list(i["faq"])
            faq_jsonld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage",
                "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": t}} for q, t in faqs]},
                ensure_ascii=False).replace("</", "<\\/")
            siblings = [{"href": f"{C.SITE}{href(a, j)}", "label": f"{a['name']}の{j['name']}"} for j in C.INDUSTRIES if j is not i] + \
                       [{"href": f"{C.SITE}{href(b, i)}", "label": f"{b['name']}の{i['name']}"} for b in C.AREAS if b is not a]
            (d / "index.html").write_text(lp.render(area=a, ind=i, indexed=indexed, faqs=faqs, faq_jsonld=faq_jsonld,
                siblings=siblings, buy=C.BUY_URL, site=C.SITE, base=C.BASE_PATH,
                url=f"{C.SITE}{href(a, i)}"), encoding="utf-8")
            if indexed: indexed_urls.append(f"{C.SITE}{href(a, i)}")
    hub_inds = [{"name": i["name"], "links": [{"href": href(a, i), "label": f"{a['name']}の{i['name']}"} for a in C.AREAS]} for i in C.INDUSTRIES]
    (OUT / "index.html").write_text(hub.render(industries=hub_inds, site=C.SITE, base=C.BASE_PATH), encoding="utf-8")

    # sitemap: 既存の beacon 関連エントリを入れ替え
    sm = ROOT / "sitemap.xml"; xml = sm.read_text(encoding="utf-8")
    xml = re.sub(r"\s*<url>\s*<loc>[^<]*/michishirube/beacon/[^<]*</loc>.*?</url>", "", xml, flags=re.S)
    urls = [f"{C.SITE}{C.BASE_PATH}/"] + indexed_urls
    block = "".join(f"\n  <url>\n    <loc>{u}</loc>\n    <lastmod>{today}</lastmod>\n    <changefreq>monthly</changefreq>\n    <priority>0.6</priority>\n  </url>" for u in urls)
    sm.write_text(xml.replace("</urlset>", block + "\n</urlset>"), encoding="utf-8")
    print(f"generated {len(C.AREAS)*len(C.INDUSTRIES)} pages, {len(indexed_urls)} indexed, hub + sitemap updated")

if __name__ == "__main__":
    main()
