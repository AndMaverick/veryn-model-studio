#!/usr/bin/env python3
"""Captures screenshots of the running application doing real work (real model, real checks). Run against a started Studio.
Usage: capture_screenshots.py http://127.0.0.1:8765 docs/screenshots   (needs: playwright, and Chrome installed)"""
import sys, pathlib, time
from playwright.sync_api import sync_playwright
BASE, OUT = sys.argv[1], pathlib.Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
log = []
with sync_playwright() as p:
    try:
        b = p.chromium.launch(channel="chrome")
    except Exception:
        b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1360, "height": 900}, device_scale_factor=2, color_scheme="light")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)

    pg.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const st=document.createElement('style');st.textContent='header.top{position:static!important}';document.head.append(st)})")

    def shot(name, full=True):
        # size the window to the page instead of stitching a full page capture (stitching blanks out iframes)
        h = min(int(pg.evaluate("document.documentElement.scrollHeight")), 3400)
        pg.set_viewport_size({"width": 1360, "height": max(h, 700)})
        time.sleep(0.8)
        pg.screenshot(path=str(OUT / f"{name}.png"), full_page=False)
        pg.set_viewport_size({"width": 1360, "height": 900})
        log.append(name)
        print("captured", name, flush=True)

    pg.goto(BASE); pg.wait_for_selector("#ms .stat"); time.sleep(1); shot("01_home")
    # Campaign Studio: real generation from a held out brief
    pg.goto(BASE + "/#/studio"); pg.wait_for_selector("#smp")
    opts = pg.eval_on_selector_all("#smp option", "o=>o.map(x=>[x.value,x.textContent])")
    sel = [o for o in opts if "Original 44" in o[1]][0][0]
    pg.select_option("#smp", sel)
    pg.wait_for_selector("#f_brand"); time.sleep(0.5); shot("02_studio_brief")
    pg.click("#go"); pg.wait_for_selector("text=Valid: passes every check", timeout=300000); time.sleep(2); shot("03_studio_result_desktop")
    pg.get_by_role("button", name="Mobile", exact=True).click(); time.sleep(1); shot("04_studio_result_mobile")
    pg.get_by_role("button", name="Attempts", exact=True).click(); time.sleep(0.5); shot("05_studio_attempts")
    pg.get_by_role("button", name="Inspect specification").click(); time.sleep(0.5); shot("06_studio_spec")
    # Compare: live specialized vs recorded reference, on a Final 24 brief
    pg.goto(BASE + "/#/compare"); pg.wait_for_selector("#runc")
    pg.uncheck("#s2")
    pg.click("#runc"); pg.wait_for_selector(".cmpgrid", timeout=300000); time.sleep(3); shot("07_compare_live_vs_recorded")
    pg.goto(BASE + "/#/studio"); pg.wait_for_selector("#smp")
    pg.goto(BASE + "/#/compare"); pg.wait_for_selector("#runc")
    pg.uncheck("#s1"); pg.uncheck("#s3")
    pg.click("#runc"); pg.wait_for_selector(".cmpgrid .badge.live", timeout=900000); time.sleep(3); shot("08_compare_untuned")
    # Blind mode
    pg.goto(BASE + "/#/studio"); pg.wait_for_selector("#smp")
    pg.goto(BASE + "/#/compare"); pg.wait_for_selector(".pickc")
    # pick a comparison that has two rendered emails: the live specialized + recorded one is the second newest
    boxes = pg.locator(".pickc")
    for i in range(boxes.count()):
        boxes.nth(i).uncheck()
    boxes.nth(1 if boxes.count() > 1 else 0).check()
    pg.fill("#bn", "Screenshot session"); pg.click("#mkb"); pg.wait_for_selector("[data-t=blind].on")
    pg.wait_for_selector("[data-b]"); pg.locator("[data-b]").first.click(); pg.wait_for_selector(".letter"); time.sleep(2); shot("09_blind_hidden")
    pg.locator("select").first.select_option("A"); pg.locator("input[placeholder^='Why']").first.fill("Cleaner hierarchy")
    pg.get_by_role("button", name="Save vote").first.click(); time.sleep(1)
    pg.get_by_role("button", name="Reveal identities").click(); pg.wait_for_selector("text=Revealed."); time.sleep(2); shot("10_blind_revealed")
    # Evaluation Center (runs copied in from the acceptance runs)
    pg.goto(BASE + "/#/evaluate"); pg.wait_for_selector("#start"); time.sleep(1); shot("11_evaluate_home")
    links = pg.locator("a[data-r]")
    for i in range(links.count()):
        if "Original 44" in links.nth(i).inner_text() and "specialized" in links.nth(i).locator("xpath=ancestor::tr").inner_text():
            links.nth(i).click(); break
    pg.wait_for_selector("text=briefs processed"); time.sleep(1); shot("12_evaluate_44_specialized")
    pg.locator("a[data-i]").first.click(); time.sleep(1); shot("13_evaluate_inspect_brief")
    # Understand
    pg.goto(BASE + "/#/understand"); pg.wait_for_selector("text=Original against specialized"); time.sleep(1); shot("14_understand_research")
    pg.click("[data-t=s]"); pg.wait_for_selector("text=One real training example"); time.sleep(1); shot("15_understand_how_built")
    pg.click("[data-t=m]"); pg.wait_for_selector("#madd"); shot("16_understand_materials")
    pg.click("[data-t=a]"); pg.wait_for_selector("code"); shot("17_understand_api")
    b.close()
print("page errors:", errs)
sys.exit(1 if errs else 0)
