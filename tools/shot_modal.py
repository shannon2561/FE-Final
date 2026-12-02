"""截一張指定習題步驟的彈出視窗：python tools/shot_modal.py ch03 ch03-ex01 3 0 out.png（章、題 id、第幾頁、第幾個 term）"""
import subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parent.parent
ch, ex, page, k, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8767", "--bind", "127.0.0.1"], cwd=ROOT / "web", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome")
        pg = b.new_page(viewport={"width": 1280, "height": 720})
        pg.goto(f"http://127.0.0.1:8767/index.html?s=ex&ch={ch}&id={ex}&mute=1")
        pg.wait_for_function("window.__app.phase === 'lesson' && window.__app.view === 'board'", timeout=90000)
        pg.click("#h-play")
        for _ in range(page):
            pg.click("#h-next"); pg.wait_for_timeout(300)
        pg.click(f"#boards-in .term >> nth={k}")
        pg.wait_for_selector("#modal:not([hidden])")
        pg.wait_for_timeout(500)
        pg.screenshot(path=out)
        b.close()
finally:
    srv.terminate()
