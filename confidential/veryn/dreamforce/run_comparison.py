"""Runs the specialized model on the Dreamforce briefs through the local Studio API and renders a side by side
comparison with the Veryn workflow emails. Studio must be running. Usage: python run_comparison.py OUTDIR"""
import json, html, os, sys, time, urllib.request
BASE = os.environ.get("STUDIO_URL", "http://127.0.0.1:8765")
here = os.path.dirname(os.path.abspath(__file__)); out = sys.argv[1]; os.makedirs(out, exist_ok=True)
briefs = json.load(open(os.path.join(here, "briefs.json")))
labels = ["Email 1 (opener)", "Email 2 (deep dive)", "Email 3 (close)"]
results = []
for i, b in enumerate(briefs, 1):
    t0 = time.time()
    req = urllib.request.Request(BASE + "/api/generate?wait=1", data=json.dumps({"brief": b, "model": "specialized"}).encode())
    job = json.loads(urllib.request.urlopen(req, timeout=1800).read())["job"]
    r = job["result"]; wall = round(time.time() - t0, 1)
    open(os.path.join(out, f"studio_{i}.html"), "w").write(r.get("html") or "")
    results.append({"brief_id": b["id"], "valid": r["valid"], "attempts": r["summary"]["attempts"], "seconds": r["summary"]["seconds"], "wall_seconds": wall,
                    "first_attempt_valid": r["summary"].get("first_attempt_valid"), "peak_memory_gb": r["summary"].get("peak_memory_gb"),
                    "subject": (r.get("spec") or {}).get("subject"), "errors": r.get("errors") or r.get("problems"), "spec": r.get("spec")})
    print(i, "valid", r["valid"], "attempts", r["summary"]["attempts"], "seconds", r["summary"]["seconds"], flush=True)
json.dump(results, open(os.path.join(out, "results.json"), "w"), indent=1)
from playwright.sync_api import sync_playwright
def frame(src, w):
    return f'<iframe srcdoc="{html.escape(src, quote=True)}" style="width:{w}px;border:0;display:block;background:#fff" class="f"></iframe>'
cards = ""
for i in range(1, len(briefs) + 1):
    veryn = open(os.path.join(here, f"veryn_{i}.html")).read(); studio = open(os.path.join(out, f"studio_{i}.html")).read()
    s = results[i - 1]
    cards += f'''<section><h2>{labels[i-1]}</h2><div class="row"><div><div class="tag v">Veryn workflow (James, Campaign #1)</div>{frame(veryn, 640)}</div>
<div><div class="tag s">Specialized model, one run on this Mac: {"valid" if s["valid"] else "not valid"}, {s["attempts"]} attempt(s), {s["seconds"]} s, subject: {html.escape(str(s["subject"]))}</div>{frame(studio, 640)}</div></div></section>'''
page = f'''<!doctype html><meta charset=utf-8><style>body{{margin:0;background:#f4f1ec;font-family:-apple-system,Helvetica,Arial,sans-serif;color:#1b1b1b}}main{{padding:28px 32px;width:1344px}}h1{{font-family:Georgia,serif;font-size:30px;margin:0 0 6px}}p.s{{margin:0 0 24px;color:#555}}section{{margin:0 0 36px}}h2{{font-family:Georgia,serif;font-size:22px;margin:0 0 10px}}.row{{display:flex;gap:32px}}.tag{{font-size:13px;font-weight:600;padding:8px 12px;border-radius:8px 8px 0 0;width:616px}}.v{{background:#dfe7f5;color:#17315f}}.s{{background:#dcefe5;color:#14513a}}</style>
<main><h1>Dreamforce comparison</h1><p class="s">Same facts, same call to action. Left: the delivered Veryn workflow email. Right: the specialized model's output, rendered by Studio's deterministic renderer.</p>{cards}</main>'''
open(os.path.join(out, "comparison.html"), "w").write(page)
with sync_playwright() as p:
    br = p.chromium.launch(channel="chrome"); pg = br.new_page(viewport={"width": 1408, "height": 900}, device_scale_factor=2)
    pg.set_content(page); pg.wait_for_timeout(6000)
    pg.evaluate("""() => document.querySelectorAll('iframe.f').forEach(f => { const d=f.contentDocument; f.style.height=(d.documentElement.scrollHeight+4)+'px'; })""")
    pg.wait_for_timeout(1500)
    for i, sec in enumerate(pg.query_selector_all("section"), 1):
        sec.screenshot(path=os.path.join(out, f"comparison_{i}.png"))
    pg.screenshot(path=os.path.join(out, "comparison_all.png"), full_page=True)
    miss = pg.evaluate("""() => [...document.querySelectorAll('iframe.f')].map(f => [...f.contentDocument.images].filter(i=>!i.complete||i.naturalWidth===0).length)""")
    print("broken images per frame:", miss)
    br.close()
print("done")
