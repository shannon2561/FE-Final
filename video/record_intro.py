"""錄開場鏡頭：門口視角（暗遮罩）→ 按鍵 → 亮暗轉場 → 座位視角 → 老師走進來 → 站定。無聲。
用法：python video/record_intro.py <輸出 mp4>
"""
import subprocess, sys, time, shutil, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
out = Path(sys.argv[1])
PORT = 8767
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"], cwd=ROOT / "web", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.0)
tmp = Path(tempfile.mkdtemp())
try:
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", headless=True, args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        ctx = br.new_context(viewport={"width": 1280, "height": 720}, record_video_dir=str(tmp), record_video_size={"width": 1280, "height": 720})
        t_page = time.time()
        pg = ctx.new_page()
        pg.goto(f"http://127.0.0.1:{PORT}/index.html?rec=1")
        pg.wait_for_function("window.__app && window.__app.phase === 'intro'", timeout=90000)
        offset = time.time() - t_page
        pg.wait_for_timeout(2500)                              # 先停在暗遮罩的門口畫面
        pg.keyboard.press("Space")
        pg.wait_for_function("window.__app.phase === 'menu'", timeout=60000)
        pg.wait_for_timeout(2500)
        ctx.close(); br.close()
    webm = next(tmp.glob("*.webm"))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0.0, offset - 0.3):.2f}", "-i", str(webm), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", "-movflags", "+faststart", str(out)], check=True)
    print("輸出", out, round(out.stat().st_size / 1e6, 1), "MB")
finally:
    srv.terminate(); shutil.rmtree(tmp, ignore_errors=True)
