"""Drives the version 1.2 conversational UI in Chromium against the scripted server. Checks the interface, not the model."""
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from playwright.sync_api import sync_playwright
from chat_fixtures import PROMPT_OK
BASE = sys.argv[1]; OUT = sys.argv[2] if len(sys.argv) > 2 else None
errs = []
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1360, "height": 900})
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None); pg.on("pageerror", lambda e: errs.append(str(e)))
    shot = lambda n: OUT and pg.screenshot(path=f"{OUT}/{n}.png")
    pg.goto(BASE + "/#/studio"); pg.wait_for_selector("#msg"); pg.fill("#msg", PROMPT_OK); pg.click("#send")
    pg.wait_for_selector("text=Valid: passes every check", timeout=60000); pg.wait_for_selector("#res iframe"); shot("chat_result")
    assert pg.locator("text=What I understood from your prompt").count() == 1
    pg.get_by_role("button", name="Mobile", exact=True).click()
    pg.fill("#msg", "Change the button to say Book a demo"); pg.click("#send"); pg.wait_for_selector("text=Revised cta", timeout=60000); shot("chat_revised")
    assert pg.locator("[data-ver]").count() >= 2
    pg.fill("#msg", "Give me three substantially different directions."); pg.click("#send"); pg.wait_for_selector("text=Direction 3", timeout=60000)
    with pg.expect_download() as dl:
        pg.get_by_role("button", name="Download HTML").click()
    pg.get_by_role("button", name="Compare with other models").click(); pg.wait_for_selector("#runp"); assert "Ashgrove" in pg.input_value("#cp")
    pg.uncheck("#p2"); pg.fill("#pl", "Reference"); pg.fill("#ph", "<html><body><h1>Reference email</h1></body></html>"); pg.click("#runp")
    pg.wait_for_selector(".cmpgrid", timeout=60000); pg.locator("summary:has-text(\"Your assessment\")").first.click(); pg.wait_for_selector(".asm select"); shot("chat_compare")
    pg.locator(".asm select").first.select_option("4"); pg.locator(".asv").first.click(); pg.wait_for_selector("text=Saved")
    pg.goto(BASE + "/#/studio"); pg.fill("#msg", ""); pg.click("#send")   # empty submit does nothing, no error
    b.close()
print("UI errors:", errs); sys.exit(1 if errs else 0)
