"""組一章的影片：開場鏡頭 + 課程講解 + 每題習題，接成一支 mp4。
有配音（voice_work/narration/<章>/ 的 wav 和 durations.json 已複製到 web/assets/voice/<章>/）就把聲音接上；沒有就是無聲、靠畫面上的字幕。
用法：python video/make_chapter_video.py <章 id，例如 ch02> [輸出資料夾，預設 video/out]
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
ch = sys.argv[1]
outdir = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "video" / "out"
outdir.mkdir(parents=True, exist_ok=True)
cj = json.load(open(ROOT / "web" / "data" / "content.json", encoding="utf-8"))
c = next(x for x in cj["chapters"] if x["id"] == ch)
VOICE = ROOT / "web" / "assets" / "voice" / ch
env = dict(os.environ, PYTHONUTF8="1")
parts = []
tmp = Path(tempfile.mkdtemp())


def run(args):
    subprocess.run([sys.executable, *args], check=True, env=env, cwd=ROOT)


intro = outdir / "intro.mp4"
if not intro.exists():
    run(["video/record_intro.py", str(intro)])
parts.append(intro)
jobs = ([("lec", "-", outdir / f"{ch}_lecture.mp4")] if c.get("lecture") else []) + [("ex", e["id"], outdir / f"{e['id']}.mp4") for e in c["exercises"]]
for kind, ex_id, mp4 in jobs:
    if not mp4.exists():
        run(["video/record_solver.py", kind, ex_id, str(mp4)])
    parts.append(mp4)

lst = tmp / "list.txt"
lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
silent = tmp / "silent.mp4"
# 用同一組編碼參數重編一次，避免各段規格不一造成接縫；1280x720、15 fps 足夠（畫面是靜態內容），體積小
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-r", "15", "-c:v", "libx264", "-crf", "28", "-pix_fmt", "yuv420p", str(silent)], check=True)

final = outdir / f"{ch}.mp4"
have_voice = (VOICE / "durations.json").exists()
if have_voice:
    # 每段的 timeline.json 給每個步驟的起點；音檔依起點排進去，intro 的長度當作偏移
    def dur(p):
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True)
        return float(r.stdout)
    inputs, filt, off, n = [], [], 0.0, 0
    for p in parts:
        tj = p.with_suffix(".timeline.json")
        if tj.exists():
            for row in json.load(open(tj, encoding="utf-8")):
                w = VOICE / f"{row['key']}.wav"
                if w.exists():
                    inputs += ["-i", str(w)]
                    filt.append(f"[{n}:a]adelay={int((off + row['start']) * 1000)}|{int((off + row['start']) * 1000)}[a{n}]")
                    n += 1
        off += dur(p)
    mix = "".join(f"[a{i}]" for i in range(n)) + f"amix=inputs={n}:normalize=0[aout]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(silent), *inputs, "-filter_complex", ";".join(filt + [mix]), "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "96k", "-shortest", str(final)], check=True)
else:
    silent.replace(final)
print("輸出", final, round(final.stat().st_size / 1e6, 1), "MB", "（有配音）" if have_voice else "（無聲，只有字幕）")
