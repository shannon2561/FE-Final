"""只把口白裡的英文變數字母換成中文唸法，其他（數字、符號、希臘字母、dt、dz、ln）照語音包原本的 pronounce 處理。
GPT-SoVITS 用中文模式唸單獨的英文字母常唸錯，所以 S、K、T、a、b 這類變數改成中文字母名。"""
import re

LETTER = {"a": "欸", "b": "逼", "c": "西", "d": "低", "e": "依", "f": "艾夫", "g": "吉", "h": "欸曲", "i": "愛", "j": "傑",
          "k": "開", "l": "艾樂", "m": "艾姆", "n": "恩", "o": "歐", "p": "屁", "q": "丘", "r": "阿爾", "s": "艾斯", "t": "踢",
          "u": "優", "v": "威", "w": "達不溜", "x": "艾克斯", "y": "歪", "z": "茲"}
# 語音包原本就處理、或唸法已經可以的，不動
KEEP = {"dz", "dt", "dW", "dS", "dX", "dw", "ln", "Ito", "Itô", "PDE", "Cov", "max"}


def to_speech(text):
    def conv(m):
        w = m.group(0)
        if w in KEEP or len(w) > 2:      # 長的英文字（人名、術語）交給原本的處理
            return w
        return " " + " ".join(LETTER[c.lower()] for c in w) + " "
    # ln S、ln S_T 這類和帶下標的 S_T、S_0 照原本的唸法，不換
    keep = []
    def hold(m):
        keep.append(m.group(0)); return f"\x00{len(keep) - 1}\x00"
    t = re.sub(r"ln\s*\(?[A-Za-z](_[A-Za-z0-9]+)?|[A-Za-z]+_[A-Za-z0-9]+", hold, text)
    t = re.sub(r"(?<![A-Za-zô])[A-Za-z]+(?![A-Za-zô])", conv, t)
    t = re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m.group(1))], t)
    t = re.sub(r"(?<=[\u4e00-\u9fff]) (?=[\u4e00-\u9fff])", "", t)
    return re.sub(r"\s+", " ", t).strip()


if __name__ == "__main__":
    import sys
    for line in sys.stdin: print(to_speech(line.rstrip("\n")))
