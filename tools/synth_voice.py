"""用老師聲音（D 版：微調 GPT teacher-e15 + 原版 SoVITS + ref5）合成習題口白，對應網頁現在的播放方式。

網頁每一頁放一個音檔：
  題目頁  <題目 id>.intro.wav   （intro）
  步驟頁  <題目 id>.<步驟 id>.wav （narration，接著每一項的 say）
  答案頁  <題目 id>.outro.wav   （outro）
每一段分開合成再接起來，segments.json 記下每段開始的秒數，網頁照這個時間換字幕、亮對應的項目。

用法（在 GPT-SoVITS 的 Python 環境、有 GPU 的電腦上跑）：
  set PYTHONUTF8=1
  set GSV_DIR=D:\\GPT-SoVITS                  GPT-SoVITS 資料夾
  set FE_VOICE_PACK=C:\\...\\fe-voice-pack      語音包解壓後的資料夾
  python tools\\synth_voice.py ch02 [--ex ch02-ex01] [--speed 0.85] [--out narration]
已存在的 wav 會跳過；換參數重合前先刪掉舊的。合完跑 python tools\\install_voice.py ch02。
"""
import argparse, json, os, re, sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PACK = Path(os.environ.get("FE_VOICE_PACK", "")).resolve() if os.environ.get("FE_VOICE_PACK") else None
GSV = Path(os.environ.get("GSV_DIR", "")).resolve() if os.environ.get("GSV_DIR") else None
if not PACK or not (PACK / "models").exists():
    sys.exit("請設定 FE_VOICE_PACK 指到語音包資料夾（裡面有 models、refs、scripts）")
if not GSV or not (GSV / "GPT_SoVITS").exists():
    sys.exit("請設定 GSV_DIR 指到 GPT-SoVITS 資料夾")

ap = argparse.ArgumentParser()
ap.add_argument("chapter")
ap.add_argument("--ex", default="", help="只合成這一題，例如 ch02-ex01")
ap.add_argument("--speed", type=float, default=0.85)
ap.add_argument("--gap", type=float, default=0.12, help="句內停頓（秒）")
ap.add_argument("--pause", type=float, default=0.3, help="段與段之間的停頓（秒）")
ap.add_argument("--out", default=str(REPO / "narration"))
ap.add_argument("--ref", type=int, default=5)
ap.add_argument("--cpu", action="store_true", help="沒有 GPU 時用 CPU（很慢）")
a = ap.parse_args()
a.out = str(Path(a.out).resolve())   # 後面會切到 GPT-SoVITS 資料夾，相對路徑要先轉成絕對路徑

cj = json.load(open(REPO / "web" / "data" / "content.json", encoding="utf-8"))


def page_segments(doc):
    """和 web/js/main.js 的 pageSegs 同一套規則。"""
    out = []
    if doc.get("intro"):
        out.append((f"{doc['id']}.intro", [doc["intro"]]))
    for s in doc.get("steps", []):
        terms = s.get("terms") or []
        if any(t.get("say") for t in terms):
            segs = ([s["narration"]] if s.get("narration") else []) + [t["say"] for t in terms if t.get("say")]
        else:
            segs = [s["narration"]] if s.get("narration") else []
        if segs:
            out.append((f"{doc['id']}.{s['id']}", segs))
    if doc.get("outro"):
        out.append((f"{doc['id']}.outro", [doc["outro"]]))
    return out


chd = next(c for c in cj["chapters"] if c["id"] == a.chapter)
docs = [d for d in chd["exercises"] if not a.ex or d["id"] == a.ex]
jobs = [j for d in docs for j in page_segments(d)]
print(len(jobs), "頁要合成", flush=True)

sys.path.insert(0, str(PACK / "scripts"))
from pronounce import to_speech as pack_speech
sys.path.insert(0, str(REPO / "tools"))
from speak import to_speech as zh_speech   # 英文、數字、符號先轉成中文唸法
to_speech = lambda t: pack_speech(zh_speech(t))
os.chdir(GSV); sys.path.insert(0, str(GSV)); sys.path.insert(0, str(GSV / "GPT_SoVITS"))
import numpy as np, soundfile as sf, torch, torchaudio


def _load(path, *x, **k):
    d, sr = sf.read(str(path), dtype="float32", always_2d=True)
    return torch.from_numpy(d.T.copy()), sr


torchaudio.load = _load
from TTS_infer_pack.TTS import TTS, TTS_Config

PM = GSV / "GPT_SoVITS" / "pretrained_models"
S1 = str(PACK / "models" / "pretrained" / "s1v3.ckpt")
S2 = str(PACK / "models" / "pretrained" / "v2Pro" / "s2Gv2Pro.pth")
GPT_W = str(PACK / "models" / "GPT_weights_v2Pro" / "teacher-e15.ckpt")
r = json.load(open(PACK / "refs" / "refs.json", encoding="utf-8"))[a.ref - 1]
cfg = TTS_Config({"custom": {
    "bert_base_path": str(PM / "chinese-roberta-wwm-ext-large"), "cnhuhbert_base_path": str(PM / "chinese-hubert-base"),
    "device": "cpu" if a.cpu else "cuda", "is_half": not a.cpu, "version": "v2Pro", "t2s_weights_path": S1, "vits_weights_path": S2}})
tts = TTS(cfg)
tts.init_t2s_weights(GPT_W)          # 只換 GPT，SoVITS 維持原版，音色不變
tts.init_vits_weights(S2)


def synth(text):
    sr, audio = next(tts.run({"text": to_speech(text), "text_lang": "zh", "ref_audio_path": str(PACK / r["file"]), "prompt_text": r["text"],
                              "prompt_lang": "zh", "top_k": 15, "top_p": 1, "temperature": 0.8, "text_split_method": "cut5", "batch_size": 1,
                              "speed_factor": a.speed, "seed": 7, "repetition_penalty": 1.35, "fragment_interval": a.gap}))
    return sr, np.asarray(audio)


out = Path(a.out) / a.chapter
out.mkdir(parents=True, exist_ok=True)
dp, sp = out / "durations.json", out / "segments.json"
dur = json.load(open(dp, encoding="utf-8")) if dp.exists() else {}
seg = json.load(open(sp, encoding="utf-8")) if sp.exists() else {}
zh = lambda t: len(re.findall(r"[\u4e00-\u9fff]", t))
for key, texts in jobs:
    p = out / f"{key}.wav"
    if not p.exists():
        parts, starts, t, sr = [], [], 0.0, None
        for i, text in enumerate(texts):
            sr, audio = synth(text)
            if i:
                gap = np.zeros(int(sr * a.pause), dtype=audio.dtype)
                parts.append(gap); t += a.pause
            starts.append(round(t, 2)); parts.append(audio); t += len(audio) / sr
        sf.write(p, np.concatenate(parts), sr)
        seg[key] = starts
    x, srr = sf.read(p)
    dur[key] = round(len(x) / srr, 2)
    print(key, dur[key], "秒", round(sum(zh(s) for s in texts) / dur[key], 2), "字/秒", flush=True)
    json.dump(dur, open(dp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump(seg, open(sp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("完成", a.chapter, flush=True)
