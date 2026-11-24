"""Measure horizontal overflow at 375px and 900px for every html file in RUN_DIR/html using headless Chromium. Writes RUN_DIR/overflow.json and screenshots in RUN_DIR/shots.
This is a browser layout check. It is not an Outlook render and says nothing about Outlook compatibility.
Usage: python measure_overflow.py RUN_DIR [--no-shots]"""
import sys, json, pathlib
from playwright.sync_api import sync_playwright
run = pathlib.Path(sys.argv[1]); shots = "--no-shots" not in sys.argv
(run / "shots").mkdir(exist_ok=True); res = {}
with sync_playwright() as p:
    br = p.chromium.launch()
    for f in sorted((run / "html").glob("*.html")):
        r = {}
        for tag, w in (("mobile", 375), ("desktop", 900)):
            pg = br.new_page(viewport={"width": w, "height": 900}); pg.goto(f.resolve().as_uri())
            sw = pg.evaluate("document.documentElement.scrollWidth"); r[f"{tag}_scroll_width"] = sw; r[f"{tag}_overflow"] = sw > w + 1
            if shots: pg.screenshot(path=str(run / "shots" / f"{f.stem}__{tag}.png"), full_page=True)
            pg.close()
        res[f.stem] = r
    br.close()
json.dump(res, open(run / "overflow.json", "w"), indent=1)
print(len(res), "files;", sum(1 for v in res.values() if v["mobile_overflow"]), "mobile overflow;", sum(1 for v in res.values() if v["desktop_overflow"]), "desktop overflow")
