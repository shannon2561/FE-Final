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


import cv2
sys.path.insert(0, str(HERE))
import grade as G
GR = HERE / "out" / "graded"


def graded(d):
    """grade every frame (bloom, tone, vignette, grain) into out/graded/<clip>/ and return that folder"""
    g = GR / d.name
    g.mkdir(parents=True, exist_ok=True)
    for i, f in enumerate(sorted(d.glob("*.png"))):
        dst = g / f.name
        if not dst.exists() or dst.stat().st_mtime < f.stat().st_mtime:
            cv2.imwrite(str(dst), G.grade(cv2.imread(str(f)), seed=i, grain=0.007))
    return g


for d in sorted(FR.iterdir()):
    if want and d.name not in want:
        continue
    if not d.is_dir():
        continue
    d = graded(d)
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
