"""Runs axe-core (WCAG 2 A and AA, 2.1 A and AA) on the Studio screens at desktop and phone width, including the generating state. Usage: axe_check.py BASE_URL [path/to/axe.min.js] (npm i axe-core). Automated checks only; they do not replace a manual accessibility review."""
import json
import sys
import pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/'tests'))
from chat_fixtures import PROMPT_OK
from playwright.sync_api import sync_playwright
BASE=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8765'
AX=open(sys.argv[2] if len(sys.argv)>2 else 'node_modules/axe-core/axe.min.js').read()
out={}
with sync_playwright() as p:
    b=p.chromium.launch()
    for tag,vp in (('desktop',{'width':1280,'height':800}),('mobile',{'width':390,'height':800})):
        pg=b.new_page(viewport=vp); pg.goto(BASE+'/#/studio'); pg.wait_for_selector('#msg'); pg.wait_for_timeout(1500)
        def run(label):
            pg.evaluate(AX); r=pg.evaluate("axe.run(document,{runOnly:['wcag2a','wcag2aa','wcag21a','wcag21aa']})")
            out[f'{tag}:{label}']=[(v['id'],v['impact'],len(v['nodes'])) for v in r['violations']]
        run('home')
        # loading / stages state
        pg.fill('#msg', PROMPT_OK); pg.click('#send'); pg.wait_for_timeout(700); run('generating')
        pg.wait_for_selector('text=Valid: passes every check', timeout=60000); pg.wait_for_timeout(800); run('result')
        for nav in ('Compare','Evaluate','Behind the curtain'):
            pg.get_by_role('link',name=nav).first.click(); pg.wait_for_timeout(900); run(nav)
        pg.close()
    b.close()
print(json.dumps(out,indent=1))
