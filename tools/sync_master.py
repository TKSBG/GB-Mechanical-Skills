"""Refresh only the declared public files inside the portable skill.

Use --check on CI. Embedded files need to work when only the skill is fetched.
"""

import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MASTER = ROOT / "skills/mechanical-engineering-drawing"
MODULES = """__init__ balloons bundle draw_geometry draw_sheet draw_spindle drawing dxf_review
first_article process process_print process_stages route search shaft shaft_sheet""".split()


def files():
    for name in [m + ".py" for m in MODULES] + ["case.html"]:
        yield "scripts/gbmech/" + name, (ROOT / "gbmech" / name).read_bytes()
    for name in ("skills.json", "sources.json"):
        yield "scripts/gbmech/data/" + name, (ROOT / "catalog" / name).read_bytes()
    for name in ("after.pdf", "spindle.step", "plan.json", "workshop.json"):
        yield "scripts/gbmech/sample/" + name, (
            ROOT / "examples/spindle" / name
        ).read_bytes()
    for name in ("intent.json", "make_step.py"):
        yield "assets/shaft/" + name, (ROOT / "examples/shaft" / name).read_bytes()
    for name in ("shaft", "balloons", "dxf-review", "first-article", "process"):
        doc = (ROOT / "docs" / (name + ".md")).read_text("utf8")
        doc = doc.replace(
            "](../", "](https://github.com/TKSBG/GB-Mechanical-Skills/blob/main/"
        )
        yield "references/" + name + ".md", (
            "> 下列命令用于源码仓库。独立安装时使用[总入口](../SKILL.md)列出的命令。\n\n"
            + doc
        ).encode("utf8")
    for item in sorted((ROOT / "skills").glob("gb-*/SKILL.md")):
        body = item.read_text("utf8").split("---", 2)[-1].strip()
        body = re.sub("## 直接运行.*?(?=## |$)", "", body, flags=re.S)
        body = body.replace("](references/sources.md)", "](../sources.md)")
        body = body.replace("本专题查阅清单", "总查阅清单")
        body = body.replace("python scripts/search.py", "python scripts/draw.py search")
        if item.parent.name == "gb-zwcad-review":
            body = body.replace("或本机 MCP", "")
            body = re.sub(
                r"\[公开只读 MCP\].*",
                "复核时先用本包的 `python scripts/draw.py audit-dxf` 检查导出实体。原生对象语义须回到相应 CAD 中核实。",
                body,
            )
        yield "references/topics/" + item.parent.name + ".md", (body + "\n").encode(
            "utf8"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    for name, data in files():
        dest = MASTER / name
        if dest.is_file() and dest.read_bytes() == data:
            continue
        if check:
            raise SystemExit("Run tools/sync_master.py to update " + name)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)


if __name__ == "__main__":
    main()
