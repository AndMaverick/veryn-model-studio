#!/usr/bin/env python3
"""Builds a side by side gallery for one campaign prompt from outputs that already exist. Nothing is generated here.
Usage: build_comparison_gallery.py MANIFEST.json OUTDIR
MANIFEST.json: {"title": str, "cases": [{"id","title","prompt","expected":[str],"columns":[{"label","provenance","conditions","html_file"|null,"note"}]}]}
For every column it renders a desktop and a mobile screenshot of the HTML exactly as given, and computes the same automated measures from the HTML text.
Subjective notes are not produced here and no ratings are invented."""
import json, pathlib, re, sys
from playwright.sync_api import sync_playwright

man = json.loads(pathlib.Path(sys.argv[1]).read_text())
root = pathlib.Path(sys.argv[1]).resolve().parent
OUT = pathlib.Path(sys.argv[2]); (OUT / "img").mkdir(parents=True, exist_ok=True)


def text_of(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(style|script)[\s\S]*?</\1>", "", h or ""))).strip()


def q(x):
    return (x or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("&#x27;", "'").replace("&#39;", "'").replace("&amp;", "&").lower()


def measures(h, expected):
    t = text_of(h)
    low = q(h) + " " + q(t)
    hrefs = re.findall(r'href="([^"]+)"', h or "")
    return {"html_kb": round(len(h or "") / 1024, 1), "words": len(t.split()), "images": len(re.findall(r"<img\b", h or "")), "links": len(hrefs),
            "required_items_present": sum(1 for e in expected if q(e) in low), "required_items_total": len(expected),
            "missing": [e for e in expected if q(e) not in low]}


rows = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for case in man["cases"]:
        for c in case["columns"]:
            key = f"{case['id']}_{re.sub(r'[^a-z0-9]+', '_', c['label'].lower()).strip('_')}"
            h = (root / c["html_file"]).read_text() if c.get("html_file") else None
            c["key"] = key
            if h:
                for kind, w in (("desktop", 760), ("mobile", 390)):
                    pg = b.new_page(viewport={"width": w, "height": 900}, device_scale_factor=1)
                    pg.set_content(h, wait_until="load")
                    pg.screenshot(path=str(OUT / "img" / f"{key}_{kind}.png"), full_page=True)
                    pg.close()
            c["measures"] = measures(h, case.get("expected", [])) if h else None
    b.close()
md = [f"# {man['title']}", "", man.get("intro", ""), ""]
for case in man["cases"]:
    md += [f"## {case['title']}", "", "Original instructions, identical for every column:", "", "```text", case["prompt"], "```", "", "| Column | Provenance | Conditions | HTML size | Words | Images | Links | Required items present |", "|---|---|---|---|---|---|---|---|"]
    for c in case["columns"]:
        m = c.get("measures")
        md.append(f"| {c['label']} | {c['provenance']} | {c['conditions']} | " + (f"{m['html_kb']} KB | {m['words']} | {m['images']} | {m['links']} | {m['required_items_present']} of {m['required_items_total']}" if m else "no valid output | | | | ") + " |")
    md += ["", "Automated measures are computed by code from each HTML file in the same way. They count items; they do not judge design.", ""]
    for c in case["columns"]:
        if c.get("measures") and c["measures"]["missing"]:
            md.append(f"- {c['label']} is missing: " + "; ".join(c["measures"]["missing"]))
        if c.get("note"):
            md.append(f"- {c['label']}: {c['note']}")
    md.append("")
    md.append("| " + " | ".join(c["label"] for c in case["columns"]) + " |")
    md.append("|" + "---|" * len(case["columns"]))
    for kind in ("desktop", "mobile"):
        md.append("| " + " | ".join((f"![{c['label']} {kind}](img/{c['key']}_{kind}.png)" if c.get("html_file") else "no output") for c in case["columns"]) + " |")
    md.append("")
(OUT / "README.md").write_text("\n".join(md))
(OUT / "measures.json").write_text(json.dumps({c["id"]: {k["label"]: k.get("measures") for k in c["columns"]} for c in man["cases"]}, indent=1))
print("wrote", OUT)
