import sys
from playwright.sync_api import sync_playwright
BASE = "http://127.0.0.1:4173/"
out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/shots"
import os; os.makedirs(out, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, vp in (("m", {"width": 390, "height": 844}), ("pc", {"width": 1280, "height": 900})):
        ctx = b.new_context(viewport=vp, device_scale_factor=1 if name == "pc" else 2)
        pg = ctx.new_page()
        errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        for route in ("", "#/team", "#/school", "#/school/平子小"):
            pg.goto(BASE + route); pg.wait_for_selector(".page"); pg.wait_for_timeout(700)
            pg.screenshot(path=f"{out}/{name}_{route.strip('#/').replace('/','_') or 'overall'}.png", full_page=True)
        print(name, "console errors:", errs)
    b.close()
