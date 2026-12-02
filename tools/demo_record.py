"""錄一支網頁操作示範影片到 tools/demo/（Playwright 錄影）。"""
import subprocess, sys, time, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "demo"; OUT.mkdir(exist_ok=True)
PORT = 8766
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"], cwd=ROOT / "web", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required"])
        ctx = b.new_context(viewport={"width": 1280, "height": 720}, record_video_dir=str(OUT), record_video_size={"width": 1280, "height": 720})
        pg = ctx.new_page()
        pg.goto(f"http://127.0.0.1:{PORT}/index.html")
        pg.wait_for_function("window.__app && window.__app.phase === 'intro'", timeout=30000)
        pg.wait_for_timeout(1500)
        pg.keyboard.press("Space")
        pg.wait_for_function("window.__app.phase === 'menu'", timeout=60000)
        pg.wait_for_timeout(1500)
        for ch in ["ch03", "ch07", "ch02"]:
            pg.hover(f"[data-ch={ch}]"); pg.wait_for_timeout(1500)
        pg.click("[data-ch=ch02]"); pg.wait_for_timeout(1000)
        pg.click("[data-ex='ch02-ex04']")
        pg.wait_for_function("window.__app.phase === 'lesson' && window.__app.view === 'board'", timeout=60000)
        pg.wait_for_timeout(2500)
        for _ in range(3):
            pg.click("#h-next"); pg.wait_for_timeout(3500)
        pg.click("#boards-in .term >> nth=2")
        pg.wait_for_selector("#modal:not([hidden])", timeout=5000)
        pg.wait_for_timeout(3500)
        pg.mouse.wheel(0, 500); pg.wait_for_timeout(2000)
        pg.mouse.wheel(0, -500); pg.wait_for_timeout(800)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(2500)
        v = pg.video
        ctx.close(); b.close()
        print(v.path())
finally:
    srv.terminate()
