"""Drives the real UI in Chromium. Against the scripted server this checks the interface, not the model."""
import sys, json
from playwright.sync_api import sync_playwright
BASE = sys.argv[1]; OUT = sys.argv[2] if len(sys.argv) > 2 else None
errs = []
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1360, "height": 900}, device_scale_factor=2)
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None); pg.on("pageerror", lambda e: errs.append(str(e)))
    def shot(n):
        if OUT: pg.screenshot(path=f"{OUT}/{n}.png")
    pg.goto(BASE); pg.wait_for_selector(".action"); pg.wait_for_selector("#ms .stat"); shot("home")
    pg.goto(BASE + "/#/studio"); pg.wait_for_selector("#smp")
    opts = pg.eval_on_selector_all("#smp option", "o=>o.map(x=>[x.value,x.textContent])")
    v = [o for o in opts if "Original 44" in o[1]][0][0]
    pg.select_option("#smp", v); pg.click("#go")
    pg.wait_for_selector("#out iframe", timeout=60000); pg.wait_for_selector("text=Valid: passes every check"); shot("studio_result")
    pg.get_by_role("button", name="Mobile", exact=True).click(); shot("studio_mobile")
    pg.get_by_role("button", name="Inspect specification").click(); assert pg.locator("pre").count() >= 1
    pg.get_by_role("button", name="Attempts", exact=True).click(); pg.get_by_role("button", name="Edit", exact=True).click(); pg.wait_for_selector("text=Save and re-check")
    pg.goto(BASE + "/#/compare"); pg.wait_for_selector("#runc"); pg.click("#runc"); pg.wait_for_selector(".cmpgrid", timeout=60000); shot("compare")
    assert pg.locator("text=Recorded").count() >= 1 and pg.locator("text=Live").count() >= 1
    pg.goto(BASE + "/#/evaluate"); pg.wait_for_selector("#start"); shot("evaluate")
    pg.goto(BASE + "/#/understand"); pg.wait_for_selector("text=Original against specialized"); shot("research")
    pg.click("[data-t=s]"); pg.wait_for_selector("text=One real training example"); shot("how_built")
    pg.click("[data-t=m]"); pg.wait_for_selector("#madd"); pg.click("[data-t=a]"); pg.wait_for_selector("code:has-text(\"/api/generate\")")
    b.close()
print("UI errors:", errs); sys.exit(1 if errs else 0)
