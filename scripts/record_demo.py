#!/usr/bin/env python3
"""Records the demonstration video from the running application. Every generation shown is real; captions are added on top.
Usage: record_demo.py http://127.0.0.1:8765 OUTDIR   (needs: playwright, Chrome)"""
import sys, pathlib, time
from playwright.sync_api import sync_playwright
BASE, OUT = sys.argv[1], pathlib.Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
CAP = """(t)=>{let d=document.getElementById('__cap');if(!d){d=document.createElement('div');d.id='__cap';
d.style.cssText='position:fixed;left:50%;bottom:28px;transform:translateX(-50%);max-width:1000px;padding:14px 26px;border-radius:12px;background:rgba(15,23,42,.92);color:#fff;font:600 21px/1.35 -apple-system,Helvetica,Arial,sans-serif;z-index:2147483647;text-align:center;box-shadow:0 8px 30px rgba(0,0,0,.35);transition:opacity .25s';document.body.appendChild(d)}
d.style.opacity=t?1:0;d.textContent=t||''}"""
marks = []
with sync_playwright() as p:
    try: b = p.chromium.launch(channel="chrome")
    except Exception: b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 800}, record_video_dir=str(OUT), record_video_size={"width": 1280, "height": 800})
    pg = ctx.new_page(); t0 = time.time()
    def cap(t, hold=3.0):
        pg.evaluate(CAP, t); marks.append((round(time.time()-t0,1), t)); time.sleep(hold)
    def go(h, sel):
        pg.goto(BASE + h); pg.wait_for_selector(sel); pg.evaluate("document.addEventListener&&0")
    pg.goto(BASE); pg.wait_for_selector("#ms .stat"); time.sleep(1)
    cap("Veryn Model Studio opens on this Mac after one double-click. Everything runs locally.", 4)
    cap("The home page checks the pinned model and adapter before anything runs.", 3.5)
    go("/#/studio", "#smp")
    opts = pg.eval_on_selector_all("#smp option", "o=>o.map(x=>[x.value,x.textContent])")
    sel = [o for o in opts if "Original 44" in o[1]][0][0]
    pg.select_option("#smp", sel); pg.wait_for_selector("#f_brand"); time.sleep(0.8)
    cap("A campaign brief: audience, goal, facts, call to action, claims to avoid.", 4)
    cap("Generating now with the specialized model. This is a real run, shown in real time.", 1.5)
    pg.click("#go")
    pg.wait_for_selector("text=Valid: passes every check", timeout=300000); time.sleep(1.5)
    cap("Done. The email passes every automated check: structure, required content, no prohibited claims.", 4)
    pg.get_by_role("button", name="Mobile", exact=True).click(); time.sleep(1)
    cap("The same email on a phone.", 3)
    pg.get_by_role("button", name="Attempts", exact=True).click(); time.sleep(0.5)
    cap("Every attempt, time and memory use is recorded.", 3.5)
    go("/#/compare", "#runc"); pg.uncheck("#s2")
    cap("Compare: the specialized model next to a recorded reference output for the same brief.", 2.5)
    pg.click("#runc"); pg.wait_for_selector(".cmpgrid", timeout=300000); time.sleep(2.5)
    pg.locator(".cmpgrid").first.scroll_into_view_if_needed(); pg.evaluate("window.scrollBy(0,-90)"); time.sleep(3)
    cap("Side by side. The left is generated live on this Mac now; the other is a stored reference run.", 4.5)
    go("/#/compare", ".pickc")
    boxes = pg.locator(".pickc")
    for i in range(boxes.count()): boxes.nth(i).uncheck()
    pick = None
    for i in range(boxes.count()):
        t = boxes.nth(i).locator("xpath=ancestor::*[self::tr or self::div or self::label][1]").inner_text()
        if "Specialized" in t and "Claude" in t and "Original" not in t: pick = i; break
    boxes.nth(pick if pick is not None else 0).check()
    pg.fill("#bn", "Demo session " + time.strftime("%H%M")); pg.click("#mkb"); time.sleep(1.5)
    try: pg.wait_for_selector("[data-t=blind].on", timeout=8000)
    except Exception: pg.get_by_text("Blind mode", exact=True).first.click(); time.sleep(1)
    cap("Blind evaluation: the labels are hidden so judging is fair.", 3)
    pg.wait_for_selector("[data-b]", timeout=20000); pg.locator("[data-b]").first.click(); pg.wait_for_selector(".letter"); time.sleep(2.5)
    pg.locator("select").first.select_option("A"); pg.locator("input[placeholder^='Why']").first.fill("Cleaner hierarchy")
    pg.get_by_role("button", name="Save vote").first.click(); time.sleep(1)
    pg.get_by_role("button", name="Reveal identities").click(); pg.wait_for_selector("text=Revealed."); time.sleep(1)
    pg.locator("text=Revealed.").first.scroll_into_view_if_needed(); pg.evaluate("window.scrollBy(0,-200)"); time.sleep(1)
    cap("Vote, then reveal which model produced which email.", 4)
    go("/#/understand", "text=Original against specialized"); time.sleep(1)
    cap("The research, reproduced: 44 held-out briefs, original model against the specialized one.", 5)
    pg.click("[data-t=s]"); pg.wait_for_selector("text=One real training example"); time.sleep(1)
    cap("How it was built: the training data, the method and the exact versions pinned for repeat results.", 5)
    cap("Veryn Model Studio. Local, reproducible and ready to extend.", 3.5)
    path = pg.video.path(); ctx.close(); b.close()
print("VIDEO", path); import json; json.dump(marks, open(OUT/"marks.json","w"))
