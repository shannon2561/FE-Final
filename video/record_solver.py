"""把解題面板自動播放的畫面錄成影片（無聲）。
用法：python video/record_solver.py <lec|ex> <習題 id，例如 ch02-ex04；課程講解免填> <輸出 mp4>
講解的長度來自 solver.total（有口白音檔後會是音檔長度）。錄到播完為止。
"""
import subprocess, sys, time, shutil, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
kind = sys.argv[1]
ex_id = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != "-" else ""
out = Path(sys.argv[3])
import os
PORT = int(os.environ.get("REC_PORT", 8766))
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"], cwd=ROOT / "web", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.0)
tmp = Path(tempfile.mkdtemp())
try:
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", headless=True, args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        ctx = br.new_context(viewport={"width": 1280, "height": 720}, record_video_dir=str(tmp), record_video_size={"width": 1280, "height": 720})
        t_page = time.time()
        pg = ctx.new_page()
        q = f"s={kind}&rec=1&play=1" + (f"&id={ex_id}" if ex_id else "")
        pg.goto(f"http://127.0.0.1:{PORT}/index.html?{q}")
        pg.wait_for_selector("#solver:not([hidden]) .step", timeout=90000)
        total = pg.evaluate("window.__app.solver.total")
        offset = (time.time() - t_page) - pg.evaluate("window.__app.solver.t")   # 影片開頭到「講解開始播放」的秒數，之後裁掉
        tl = pg.evaluate("window.__app.solver.timeline.map((r, i) => ({key: window.__app.solver.voiceKey(window.__app.solver.steps[i]), start: r.start, dur: r.dur}))")
        out.with_suffix(".timeline.json").write_text(__import__("json").dumps(tl, ensure_ascii=False), encoding="utf-8")
        print(f"講解長度 {total:.1f} 秒，開始錄")
        pg.wait_for_function("window.__app.solver.t >= window.__app.solver.total - 0.05", timeout=int(total * 1000 + 60000))
        pg.wait_for_timeout(1200)
        ctx.close()
        br.close()
    webm = next(tmp.glob("*.webm"))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0.0, offset - 0.3):.2f}", "-i", str(webm), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "24", "-movflags", "+faststart", str(out)], check=True)
    print("輸出", out, round(out.stat().st_size / 1e6, 1), "MB")
finally:
    srv.terminate()
    shutil.rmtree(tmp, ignore_errors=True)
