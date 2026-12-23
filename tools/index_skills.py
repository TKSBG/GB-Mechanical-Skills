"""Refresh self-contained skill lookups and per-topic reading lists."""
import json
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]


def applies(record, ref):
    if record["kind"] == "handbook":
        return ref in record["id"]
    number = record["id"].split()[-1].split("-")[0]
    return number == ref or number.startswith(ref + ".")


def main():
    catalog = ROOT / "catalog"
    skills = json.loads((catalog / "skills.json").read_text("utf8"))
    records = json.loads((catalog / "sources.json").read_text("utf8"))
    for skill in skills:
        base = ROOT / "skills" / skill["id"]
        if not re.fullmatch(r"(?:gb-[a-z-]+|mechanical-engineering-drawing)", skill["id"]):
            raise ValueError("Invalid skill id")
        if skill["id"] in ("gb-reference-search", "gb-handbook-guide"):
            (base / "scripts").mkdir(exist_ok=True)
            (base / "assets").mkdir(exist_ok=True)
            shutil.copyfile(ROOT / "gbmech" / "search.py", base / "scripts" / "search.py")
            data = records if skill["id"] == "gb-reference-search" else [
                item for item in records if item["kind"] == "handbook"]
            (base / "assets" / "sources.json").write_text(
                json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8", newline="\n")
        items = [r for r in records if any(applies(r, ref) for ref in skill["refs"])]
        if not items:
            raise ValueError(skill["id"])
        rows = ["# " + skill["title"] + " · 查阅入口", "",
                "按任务筛选的候选资料。状态为核对日快照，正式使用前复查实施、替代和范围。", "",
                "| 来源 | 用途 | 建档状态 | 核对日 |", "|---|---|---|---|"]
        for item in items:
            rows.append("| [{id}]({url}) · {title} | {use} | {status} | {checked} |".format(**item))
        (base / "references").mkdir(exist_ok=True)
        (base / "references" / "sources.md").write_text("\n".join(rows) + "\n", encoding="utf8", newline="\n")
        page = base / "SKILL.md"
        text = page.read_text(encoding="utf8")
        if "(references/sources.md)" not in text:
            page.write_text(text.replace("[专题检索]", "[本专题查阅清单](references/sources.md) · [专题检索]"),
                            encoding="utf8", newline="\n")


if __name__ == "__main__":
    main()
