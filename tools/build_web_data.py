"""把 content/ 的 YAML 轉成網頁用的 web/data/content.json，順便算出每個概念頁的反向連結。
用法：python tools/build_web_data.py   （先跑 tools/check_content.py）
"""
import json
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
OUT = ROOT / "web" / "data" / "content.json"


def load(p):
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def main():
    chapters = sorted(load(CONTENT / "chapters.yaml"), key=lambda c: c["id"])   # 子代理各自附加章節，這裡統一依章號排序
    concepts = {}
    for p in sorted((CONTENT / "concepts").glob("*.yaml")):
        c = load(p)
        concepts[c["id"]] = {k: c.get(k) for k in ("id", "title", "summary", "keywords", "body", "links")}
        concepts[c["id"]]["links"] = c.get("links") or []
        concepts[c["id"]]["backlinks"] = []

    out_chapters = []
    for ch in chapters:
        entry = {"id": ch["id"], "title": ch["title"], "lecture": None, "exercises": []}
        d = CONTENT / ch["id"]
        lec = d / "lecture.yaml"
        if lec.exists():
            entry["lecture"] = load(lec)
        for p in sorted(d.glob("ex*.yaml")):
            entry["exercises"].append(load(p))
        out_chapters.append(entry)

        def note(step_owner_title, kind, owner_id, steps):
            for s in steps:
                for why in [t["why"] for t in s.get("terms", [])] + list(s.get("see") or []):   # see：這一步只放連結、不放箭頭的概念
                    ref = {"kind": kind, "id": owner_id, "title": step_owner_title, "step": s["id"]}
                    if ref not in concepts[why]["backlinks"]:
                        concepts[why]["backlinks"].append(ref)

        if entry["lecture"]:
            steps = []
            for sec in entry["lecture"].get("sections", []):
                steps += sec.get("steps", [])
            note(entry["lecture"]["title"] + "（課程講解）", "lecture", entry["lecture"]["id"], steps)
        for ex in entry["exercises"]:
            note(ex["title"], "exercise", ex["id"], ex.get("steps", []))

    for cid, c in concepts.items():
        for target in c["links"]:
            ref = {"kind": "concept", "id": cid, "title": c["title"]}
            if ref not in concepts[target]["backlinks"]:
                concepts[target]["backlinks"].append(ref)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"chapters": out_chapters, "concepts": concepts}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"寫出 {OUT}：{len(out_chapters)} 章，{sum(len(c['exercises']) for c in out_chapters)} 題，{len(concepts)} 個概念頁")


if __name__ == "__main__":
    main()
