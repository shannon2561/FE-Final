"""用 Chrome 把網頁走一遍並截圖（截圖放 tools/shots/）。
流程：門口遮罩 → 按鍵 → 老師走進來 → 白板上選章節 → 選習題 → 推近到白板 → 一步一頁、標出講到的項 → 點項目轉到投影幕 → 點下去 → 回白板
需要 web/assets/scene/ 裡的影片（blender/encode_scenes.py 產生）。"""
import subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "tools" / "shots"
SHOTS.mkdir(exist_ok=True)
PORT = 8765
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"], cwd=ROOT / "web", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required"])
        pg = b.new_page(viewport={"width": 1600, "height": 900})
        problems = []
        pg.on("console", lambda m: problems.append(m.text) if m.type in ("error",) else None)
        pg.on("pageerror", lambda e: problems.append(str(e)))
        pg.goto(f"http://127.0.0.1:{PORT}/index.html")
        pg.wait_for_function("window.__app && window.__app.phase === 'intro'", timeout=30000)
        pg.screenshot(path=SHOTS / "1-intro.png")
        pg.keyboard.press("Space")
        pg.wait_for_timeout(700)
        pg.screenshot(path=SHOTS / "2-flash.png")
        pg.wait_for_function("window.__app.phase === 'walkin'", timeout=10000)
        pg.wait_for_timeout(3000)
        pg.screenshot(path=SHOTS / "3-teacher-walks.png")
        if pg.evaluate("window.__app.phase") == "walkin":
            pg.mouse.click(800, 450)                               # 點一下跳過走路
        pg.wait_for_function("window.__app.phase === 'menu'", timeout=30000)
        pg.wait_for_timeout(800)
        pg.screenshot(path=SHOTS / "4-menu.png")
        pg.click("[data-ch=ch02]")
        pg.wait_for_timeout(300)
        pg.screenshot(path=SHOTS / "5-modes.png")
        pg.click("[data-ex='ch02-ex04']")
        pg.wait_for_function("window.__app.phase === 'lesson' && window.__app.lesson && window.__app.view === 'board'", timeout=60000)
        pg.wait_for_timeout(1500)
        pg.screenshot(path=SHOTS / "6-lesson-problem.png")
        pg.click("#h-next")
        pg.wait_for_timeout(2500)
        pg.screenshot(path=SHOTS / "7-lesson-step1.png")
        print("terms on page:", pg.locator("#boards-in .term").count(), "marked now:", pg.locator("#boards-in .term.mark").count())
        pg.hover("#boards-in .fb-3")
        pg.wait_for_timeout(300)
        pg.screenshot(path=SHOTS / "8-hover-term.png")
        pg.click("#boards-in .term >> nth=2")
        pg.wait_for_selector("#modal:not([hidden])", timeout=5000)
        pg.wait_for_timeout(600)
        pg.screenshot(path=SHOTS / "9-modal-step.png")
        print("apply text:", pg.locator("#modal .apply").first.inner_text()[:60])
        pg.click("#modal [data-go] >> nth=0")
        pg.wait_for_timeout(400)
        pg.screenshot(path=SHOTS / "10-modal-deeper.png")
        print("crumbs:", pg.locator("#modal .crumbs").inner_text().replace(chr(10), " "))
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(500)
        assert pg.locator("#modal").is_hidden()
        pg.screenshot(path=SHOTS / "11-back-on-board.png")
        pg.click("#h-menu")
        pg.wait_for_function("window.__app.phase === 'menu'", timeout=30000)
        pg.wait_for_timeout(600)
        pg.screenshot(path=SHOTS / "12-back-to-menu.png")
        print("console problems:", len(problems), problems[:3])
        b.close()
finally:
    srv.terminate()
