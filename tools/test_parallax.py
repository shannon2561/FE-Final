"""滑鼠視差檢查：滑鼠往右，畫面（背景和白板內容）應該往左移；教學中回到原位。"""
import subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parent.parent
PORT = 8766
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"], cwd=ROOT / "web", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required"])
        pg = b.new_page(viewport={"width": 1600, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"http://127.0.0.1:{PORT}/index.html")
        pg.wait_for_function("window.__app && window.__app.phase === 'intro'", timeout=30000)
        def tr(): return pg.evaluate("[document.querySelector('#plates').style.transform, document.querySelector('#ui').style.transform]")
        pg.mouse.move(800, 450); pg.wait_for_timeout(800); print("center", tr())
        pg.mouse.move(1550, 450); pg.wait_for_timeout(1200); print("right ", tr())
        pg.mouse.move(50, 450); pg.wait_for_timeout(1200); print("left  ", tr())
        pg.screenshot(path=str(ROOT / "tools" / "shots" / "parallax-left.png"))
        print("errors", errs)
        b.close()
finally:
    srv.terminate()
