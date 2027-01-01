"""Draws the still pictures (for visitors without 3D) and the link preview from the real page.

    pip install playwright pillow
    python web/tools/pictures.py
"""
import io

from look import GO, ROOT, browser, serve
from PIL import Image
from playwright.sync_api import sync_playwright

MOMENTS = {"start": 0, "your-turn": 1.05, "the-tool": 2.05, "reasons": 3.05, "end": 4}
SETTLE = "(t) => { scene.go(t, true); for (let i = 0; i < 70; i++) scene.step(0.1); scene.draw(0.05); }"
PREVIEW = """() => { document.querySelector('.bar').style.display = 'none'; const c = document.querySelector('.find .copy');
 c.innerHTML = '<h1 style="font-size:3.5rem"><span class="plate" style="font-size:1.5rem">WhyNotFound</span>It’s installed. So why “not found”?</h1><p class="lead" style="font-size:1.4rem">A free tool that finds the program, explains the error and fixes it. By Harikant Sharma</p>'; c.style.width = '37vw'; }"""
TRY = """() => { for (const n of [1, 4, 8]) { document.querySelectorAll('.folders button')[n - 1].click(); for (let i = 0; i < 30; i++) scene.step(0.1); } scene.draw(0.05); }"""

with sync_playwright() as p:
    b = browser(p)
    address = serve()

    def take(pg, name, size=None, hide=True):
        if hide:
            pg.add_style_tag(content=".bar, .copy > * { visibility: hidden !important; } .copy::before { content: none !important; }")
        image = Image.open(io.BytesIO(pg.screenshot())).convert("RGB")
        assert max(high for _, high in image.getextrema()) > 100, f"{name} came out black"
        if size:
            image = image.resize(size, Image.LANCZOS)
        image.save(ROOT / name, **({"quality": 80, "method": 6} if name.endswith("webp") else {"optimize": True}))
        print(name)

    (ROOT / "web/stills").mkdir(exist_ok=True)
    for tail, (w, h, dpr) in {"": (1600, 1000, 1.5), "-tall": (430, 932, 2)}.items():
        for name, moment in MOMENTS.items():
            pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=dpr)
            pg.set_default_timeout(280_000)
            pg.goto(address + "?view=3d&pin")
            pg.wait_for_function("window.scene")
            pg.evaluate(GO, moment)
            pg.wait_for_timeout(150)
            pg.evaluate(SETTLE, moment)
            if name == "your-turn":
                pg.evaluate(TRY)
            take(pg, f"web/stills/{name}{tail}.webp", None if tail else (1920, 1200))
            pg.close()
    pg = b.new_page(viewport={"width": 1280, "height": 640})
    pg.set_default_timeout(280_000)
    pg.goto(address + "?view=3d&pin")
    pg.wait_for_function("window.scene")
    pg.evaluate(GO, 2.05)
    pg.wait_for_timeout(150)
    pg.evaluate(SETTLE, 2.05)
    pg.evaluate(PREVIEW)
    pg.wait_for_timeout(300)
    take(pg, "web/link-preview.png", hide=False)
    b.close()
