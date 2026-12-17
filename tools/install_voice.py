"""把合成好的口白放進網頁：narration/<章>/*.wav → web/assets/voice/<章>/*.mp3，
durations.json、segments.json 合併進網頁原有的（不會蓋掉其他頁的時間），並把章登記到 index.json。需要 ffmpeg。
用法：python tools\\install_voice.py ch02   （NARRATION_DIR 預設是 repo 裡的 narration）"""
import json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(os.environ.get("NARRATION_DIR", ROOT / "narration"))
DST = Path(os.environ.get("VOICE_DST", ROOT / "web" / "assets" / "voice"))
idx_p = DST / "index.json"
idx = json.loads(idx_p.read_text(encoding="utf-8")) if idx_p.exists() else {"chapters": []}
for ch in sys.argv[1:] or [d.name for d in SRC.iterdir() if (d / "durations.json").exists()]:
    d, out = SRC / ch, DST / ch
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for w in sorted(d.glob("*.wav")):
        mp3 = out / (w.stem + ".mp3")
        if not mp3.exists() or mp3.stat().st_mtime < w.stat().st_mtime:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(w), "-codec:a", "libmp3lame", "-q:a", "4", "-ac", "1", str(mp3)], check=True)
        n += 1
    for name in ("durations.json", "segments.json"):
        if (d / name).exists():
            old = json.loads((out / name).read_text(encoding="utf-8")) if (out / name).exists() else {}
            old.update(json.loads((d / name).read_text(encoding="utf-8")))
            (out / name).write_text(json.dumps(old, ensure_ascii=False, indent=1), encoding="utf-8")
    if ch not in idx["chapters"]:
        idx["chapters"].append(ch)
    print(ch, n, "個音檔")
idx["chapters"].sort()
idx_p.write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")
