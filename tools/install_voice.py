"""把合成好的口白放進網頁：voice_work/narration/<章>/*.wav → web/assets/voice/<章>/*.mp3，複製 durations.json，並把章 id 登記到 index.json。
用法：python tools/install_voice.py <章 id ...>（不給就裝所有已有 durations.json 的章）
mp3 的長度和 wav 差不到 0.1 秒，捲動和標記用 durations.json 的數字。"""
import json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
SRC = Path("C:/Users/johnn/tools/voice_work/narration")
DST = ROOT / "web" / "assets" / "voice"
idx_p = DST / "index.json"
idx = json.loads(idx_p.read_text(encoding="utf-8")) if idx_p.exists() else {"chapters": []}
want = sys.argv[1:]
for d in sorted(SRC.iterdir()):
    if want and d.name not in want:
        continue
    if not (d / "durations.json").exists():
        continue
    out = DST / d.name
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for w in d.glob("*.wav"):
        mp3 = out / (w.stem + ".mp3")
        if not mp3.exists() or mp3.stat().st_mtime < w.stat().st_mtime:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(w), "-codec:a", "libmp3lame", "-q:a", "4", "-ac", "1", str(mp3)], check=True)
        n += 1
    (out / "durations.json").write_text((d / "durations.json").read_text(encoding="utf-8"), encoding="utf-8")
    if d.name not in idx["chapters"]:
        idx["chapters"].append(d.name)
    print(d.name, n, "files")
idx["chapters"].sort()
idx_p.write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")
