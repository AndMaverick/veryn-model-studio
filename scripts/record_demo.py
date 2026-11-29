#!/usr/bin/env python3
"""Records the version 1.2 demonstration from the running application. Every generation shown is real inference;
captions are overlaid. Usage: record_demo.py http://127.0.0.1:8765 OUTDIR PROMPT_FILE [REFERENCE_HTML]
(needs: playwright, Chrome). PROMPT_FILE is a long campaign prompt; REFERENCE_HTML is an optional pasted reference email."""
import sys, pathlib, time, json
from playwright.sync_api import sync_playwright
BASE, OUT = sys.argv[1], pathlib.Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
PROMPT = pathlib.Path(sys.argv[3]).read_text()
REF = pathlib.Path(sys.argv[4]).read_text() if len(sys.argv) > 4 else ""
CAP = """(t)=>{let d=document.getElementById('__cap');if(!d){d=document.createElement('div');d.id='__cap';
d.style.cssText='position:fixed;left:50%;bottom:28px;transform:translateX(-50%);max-width:1000px;padding:14px 26px;border-radius:12px;background:rgba(15,23,42,.92);color:#fff;font:600 21px/1.35 -apple-system,Helvetica,Arial,sans-serif;z-index:2147483647;text-align:center;box-shadow:0 8px 30px rgba(0,0,0,.35);transition:opacity .25s';document.body.appendChild(d)}
d.style.opacity=t?1:0;d.textContent=t||''}"""
marks = []
SHOTS = OUT / "shots"; SHOTS.mkdir(exist_ok=True)
with sync_playwright() as p:
    try: b = p.chromium.launch(channel="chrome")
    except Exception: b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 800}, record_video_dir=str(OUT), record_video_size={"width": 1280, "height": 800})
    pg = ctx.new_page(); t0 = time.time()
    def cap(t, hold=3.0):
        pg.evaluate(CAP, t); marks.append((round(time.time()-t0,1), t)); time.sleep(hold)
    waits = []
    def wait_for(sel, label, timeout=900000):
        t = time.time(); start = round(t - t0, 1)
        pg.wait_for_selector(sel, timeout=timeout)
        waits.append({"label": label, "start": start, "end": round(time.time() - t0, 1), "real_seconds": round(time.time() - t, 1)})
    pg.goto(BASE); pg.wait_for_selector("#hp"); time.sleep(1.5)
    cap("Veryn Model Studio runs on this Mac. Nothing leaves the computer.", 3.5)
    pg.click("#hp"); pg.fill("#hp", PROMPT); time.sleep(1.2)
    pg.screenshot(path=str(SHOTS / "01_entrance.png"))
    cap("A complete campaign prompt, pasted as written.", 3)
    pg.click("#hg")
    wait_for(".stage", "stage panel visible", 60000); time.sleep(4); pg.screenshot(path=str(SHOTS / "02_stages.png")); cap("Real inference. The clock is live and nothing is staged.", 2.5)
    t_first = time.time(); start_first = round(t_first - t0, 1)
    pg.locator("text=Valid: passes every check").or_(pg.locator("text=Not valid")).first.wait_for(timeout=900000)
    waits.append({"label": "first email generated", "start": start_first, "end": round(time.time() - t0, 1), "real_seconds": round(time.time() - t_first, 1)})
    if pg.locator("text=Not valid").count():
        raise SystemExit("the demonstration prompt did not produce a valid email, so no video was made")
    time.sleep(2.5); pg.evaluate("window.scrollTo(0,0)"); pg.screenshot(path=str(SHOTS / "03_reveal.png")); cap("The finished email. Valid means it passes every automated check.", 3.5)
    pg.locator("#res iframe").first.scroll_into_view_if_needed(); time.sleep(1.2)
    pg.get_by_role("button", name="Mobile", exact=True).click(); time.sleep(1.2)
    pg.screenshot(path=str(SHOTS / "04_mobile.png")); cap("The same email on a phone.", 2.5)
    pg.get_by_role("button", name="Desktop", exact=True).click(); time.sleep(0.8)
    pg.locator("text=What I understood from your prompt").first.scroll_into_view_if_needed(); time.sleep(1)
    cap("What was understood from the prompt, and what was kept, recovered or left out.", 4.5)
    pg.evaluate("window.scrollTo(0,0)")
    pg.fill("#msg", "Change the button to say Book a private demo and do not touch anything else.")
    cap("A targeted change, in plain language.", 2.5)
    pg.click("#send"); wait_for("text=Revised cta", "targeted change"); time.sleep(2)
    cap("Only the button changed. Version 1 is kept.", 4)
    pg.fill("#msg", "Give me three substantially different creative directions.")
    cap("Alternative creative directions.", 2.5)
    pg.click("#send"); wait_for("text=Direction 3", "three directions"); time.sleep(2)
    pg.evaluate("window.scrollTo(0,0)"); pg.screenshot(path=str(SHOTS / "05_directions.png")); cap("Three different directions, each a full version that can be reopened.", 4)
    with pg.expect_download() as dl:
        pg.get_by_role("button", name="Download HTML").click()
    dl.value.save_as(str(OUT / "exported_email.html")); cap("Export: the HTML for preview, or a package with the images as separate files for sending.", 3.5)
    if REF:
        pg.get_by_role("button", name="Compare with other models").click(); pg.wait_for_selector("#runp"); time.sleep(1)
        pg.fill("#pl", "Reference email written by Claude"); pg.fill("#ph", REF); pg.uncheck("#p2")
        cap("The same prompt, side by side with a reference email written by Claude in one pass.", 3.5)
        pg.click("#runp"); wait_for(".cmpgrid", "comparison")
        pg.locator(".cmpgrid").first.scroll_into_view_if_needed(); time.sleep(3)
        pg.screenshot(path=str(SHOTS / "06_comparison.png")); cap("Each output is labelled Live or Imported. Your own ratings stay separate from automated checks.", 5)
    cap("Veryn Model Studio. Local and reproducible.", 3)
    path = pg.video.path(); ctx.close(); b.close()
json.dump(waits, open(OUT / "waits.json", "w"), indent=1)
print("VIDEO", path); json.dump(marks, open(OUT/"marks.json","w"))
