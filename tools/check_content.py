"""檢查 content/ 的知識庫連結。

1. 每條 why / links 都指到存在的概念頁
2. 每條連結鏈最後都走到 level: 國中（斷掉的列出來）
3. 列出沒有被任何地方連到的概念頁（孤兒）
4. 標題重複的概念頁
用法：python tools/check_content.py
"""
import re
import sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
BOTTOM = "國中"


def load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def main():
    concepts = {}
    problems_kw = []
    for p in sorted((CONTENT / "concepts").glob("*.yaml")):
        c = load(p)
        if c["id"] != p.stem:
            print(f"[錯] {p.name}: id 是 {c['id']}，要跟檔名一致")
        concepts[c["id"]] = c
        kws = c.get("keywords") or []
        if len(kws) < 2:
            print(f"[缺關鍵字] concepts/{p.name}: keywords 至少要 2 個（中文一個、英文標準名稱一個）")
            problems_kw.append(p.name)
        elif not any(any(ch.isascii() and ch.isalpha() for ch in k) for k in kws):
            print(f"[缺關鍵字] concepts/{p.name}: 至少要有一個英文標準名稱，方便上網搜尋")
            problems_kw.append(p.name)

    problems = len(problems_kw)
    referenced = set()

    # 主軸（課程、習題）用到的 why
    for p in sorted(CONTENT.glob("ch*/*.yaml")):
        doc = load(p)
        steps = list(doc.get("steps", []))
        for sec in doc.get("sections", []):
            steps += sec.get("steps", [])
        for step in steps:
            fa = {int(n) for n in re.findall(r"\\fa\{(\d+)\}", step.get("from", ""))}
            fb = {int(n) for n in re.findall(r"\\fb\{(\d+)\}", step.get("to", ""))}
            if step.get("slides"):
                lec = p.parent / "lecture.yaml"
                ids = set(re.findall(r"^\s+- id: ([\w-]+)", lec.read_text(encoding="utf-8"), re.M)) if lec.exists() else set()
                for sid in step["slides"]:
                    if sid not in ids:
                        print(f"[錯] {p.name} {step['id']}: slides 連到的簡報頁 {sid} 不存在")
                        problems += 1
            for w in step.get("see") or []:
                referenced.add(w)
                if w not in concepts:
                    print(f"[錯] {p.name} {step['id']}: see 連到的概念頁 {w} 不存在")
            for t in step.get("terms", []):
                for n in t.get("from", []):
                    if n not in fa:
                        print(f"[錯] {p.name} {step['id']}: terms 的 from 第 {n} 項，但原式沒有標 \\fa{{{n}}}")
                        problems += 1
                for n in t.get("to", []):
                    if n not in fb:
                        print(f"[錯] {p.name} {step['id']}: terms 的 to 第 {n} 項，但新式沒有標 \\fb{{{n}}}")
                        problems += 1
                if t.get("label"):
                    for lid in re.findall(r"\[\[([\w-]+)", t["label"]):
                        if lid not in concepts:
                            print(f"[錯] {p.name} {step['id']}: label 連到的概念頁 {lid} 不存在")
                            problems += 1
                why = t["why"]
                referenced.add(why)
                if why not in concepts:
                    print(f"[錯] {p.name} {step['id']}: why '{why}' 沒有對應的概念頁")
                    problems += 1

    # 講義（閱讀版）：推導的 why，以及文字裡 [[概念頁 id|顯示文字]] 的連結
    LINK = re.compile(r"\[\[(@?)([\w-]+)")   # [[概念頁 id|詞]]；[[@頁 id|詞]] 連到同一份講義的補充網頁
    for p in sorted(CONTENT.glob("ch*/lecture.yaml")):
        doc = load(p)
        page_ids = {pg["id"] for sec in doc.get("handout", []) for pg in sec.get("pages", [])}

        def check_links(text, where):
            nonlocal_problems = 0
            for at, cid in LINK.findall(text):
                if at:
                    if cid not in page_ids:
                        print(f"[錯] {p.name} {where}: 連結 [[@{cid}]] 沒有對應的補充網頁")
                        nonlocal_problems += 1
                else:
                    referenced.add(cid)
                    if cid not in concepts:
                        print(f"[錯] {p.name} {where}: 連結 [[{cid}]] 沒有對應的概念頁")
                        nonlocal_problems += 1
            return nonlocal_problems

        for sec in doc.get("handout", []):
            for sl in sec.get("slides", []):
                problems += check_links(sl.get("pre", "") + " " + sl.get("lead", "") + " " + sl.get("body", "") + " " + sl.get("math", ""), f"簡報 {sec['id']}/{sl['id']}")
                for e in sl.get("exercises", []):
                    if e.get("note"):
                        if e["note"] not in page_ids:
                            print(f"[錯] {p.name} 簡報 {sec['id']}/{sl['id']}: 按鈕連到的補充網頁 {e['note']} 不存在")
                            problems += 1
                        continue
                    ex = e.get("id", "")
                    if not (p.parent / f"{ex.split('-')[-1]}.yaml").exists():
                        print(f"[錯] {p.name} 簡報 {sec['id']}/{sl['id']}: 習題 {ex} 不存在")
                        problems += 1
            for pg in sec.get("pages", []):
                for b in pg.get("blocks", []):
                    texts = [b.get("text", "")]
                    step = b.get("step")
                    if step:
                        fa = {int(n) for n in re.findall(r"\\fa\{(\d+)\}", step.get("from", ""))}
                        fb = {int(n) for n in re.findall(r"\\fb\{(\d+)\}", step.get("to", ""))}
                        for t in step.get("terms", []):
                            texts.append(t.get("apply", ""))
                            for n in t.get("from", []):
                                if n not in fa:
                                    print(f"[錯] {p.name} 講義 {pg['id']}/{step['id']}: terms 的 from 第 {n} 項，但原式沒有標 \\fa{{{n}}}")
                                    problems += 1
                            for n in t.get("to", []):
                                if n not in fb:
                                    print(f"[錯] {p.name} 講義 {pg['id']}/{step['id']}: terms 的 to 第 {n} 項，但新式沒有標 \\fb{{{n}}}")
                                    problems += 1
                            why = t["why"]
                            referenced.add(why)
                            if why not in concepts:
                                print(f"[錯] {p.name} 講義 {pg['id']}/{step['id']}: why '{why}' 沒有對應的概念頁")
                                problems += 1
                    problems += check_links(" ".join(texts), f"補充網頁 {pg['id']}")

    # 概念頁之間的 links
    for cid, c in concepts.items():
        for target in c.get("links", []):
            referenced.add(target)
            if target not in concepts:
                print(f"[錯] concepts/{cid}: links 裡的 '{target}' 不存在")
                problems += 1

    # 每個被主軸直接引用的概念，往下走都要能到國中
    def reaches_bottom(cid, seen):
        if cid in seen or cid not in concepts:
            return False
        c = concepts[cid]
        if c["level"] == BOTTOM:
            return True
        return any(reaches_bottom(n, seen | {cid}) for n in c.get("links", []))

    for cid in sorted(concepts):
        c = concepts[cid]
        if c["level"] != BOTTOM and not reaches_bottom(cid, frozenset()):
            print(f"[斷鏈] {cid}（{c['title']}）往下點走不到「{BOTTOM}」層")
            problems += 1

    orphans = sorted(set(concepts) - referenced)
    for cid in orphans:
        print(f"[孤兒] {cid} 沒有被任何地方連到")

    titles = {}
    for cid, c in concepts.items():
        titles.setdefault(c["title"], []).append(cid)
    for title, ids in titles.items():
        if len(ids) > 1:
            print(f"[重複] 標題「{title}」: {ids}")
            problems += 1

    print(f"概念頁 {len(concepts)} 個，問題 {problems} 個，孤兒 {len(orphans)} 個")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
