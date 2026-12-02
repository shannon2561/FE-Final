"""把 blender/out/frames/<clip>/ 的畫格編成 web/assets/scene/<clip>.mp4（96% 以上的畫質，放大時保持像素邊緣），
pull_seat 現在是自己渲染的走回去動畫；pan_board（pan_screen 倒放）仍然倒放。單張的 still 轉 png。
用法：python encode_scenes.py [clip ...]（不給就全部編）"""
import subprocess, sys, shutil
from pathlib import Path
HERE = Path(__file__).resolve().parent
FR = HERE / "out" / "frames"
OUT = HERE.parent / "web" / "assets" / "scene"
OUT.mkdir(parents=True, exist_ok=True)
want = sys.argv[1:]


def enc(src_pattern, dst, extra=()):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "24", "-i", src_pattern, *extra, "-c:v", "libx264", "-preset", "slow", "-crf", "17",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(dst)], check=True)


for d in sorted(FR.iterdir()):
    if want and d.name not in want:
        continue
    n = len(list(d.glob("*.png")))
    if n == 0:
        continue
    if n == 1:
        shutil.copy(d / "0000.png", OUT / f"{d.name}.png")
        print(d.name, "still")
        continue
    enc(str(d / "%04d.png"), OUT / f"{d.name}.mp4")
    print(d.name, n, "frames")
    if d.name == "pan_screen":
        enc(str(d / "%04d.png"), OUT / "pan_board.mp4", ("-vf", "reverse"))
