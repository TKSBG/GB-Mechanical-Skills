"""Package a self-contained portal from local, known files. No web fetches."""

import argparse
import json
from pathlib import Path
import re
import sys
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from gbmech.bundle import generate
from gbmech.search import records


def archive(dest, folders):
    with ZipFile(dest, "x", compression=ZIP_DEFLATED) as z:
        for f in (
            ()
            if folders == ["mechanical-engineering-drawing"]
            else ("LICENSE", "NOTICE")
        ):
            z.write(ROOT / f, f)
        for skill in folders:
            source = ROOT / "skills" / skill
            if (
                not re.fullmatch(
                    r"(?:gb-[a-z-]+|mechanical-engineering-drawing)", skill
                )
                or not (source / "SKILL.md").is_file()
            ):
                raise ValueError(skill)
            for f in sorted(source.rglob("*")):
                if f.is_symlink():
                    raise ValueError(f)
                if f.is_file() and (
                    f.suffix
                    in {
                        ".md",
                        ".py",
                        ".json",
                        ".yaml",
                        ".html",
                        ".step",
                        ".csv",
                        ".pdf",
                        ".txt",
                    }
                    or f.name in {"LICENSE", "NOTICE"}
                ):
                    z.write(f, skill + "/" + f.relative_to(source).as_posix())


def build(site):
    site.mkdir(parents=True)
    files = site / "files"
    files.mkdir()
    data = records()
    skills = [r["id"] for r in data if r["kind"] == "skill"]
    archive(files / "skills.zip", skills)
    for skill in skills:
        archive(files / (skill + ".zip"), [skill])
    template = (ROOT / "web/index.html").read_text("utf8")
    assert template.count("__CATALOG_JSON__") == 1
    html = template.replace(
        "__CATALOG_JSON__", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    )
    (site / "index.html").write_text(html, encoding="utf8", newline="\n")
    (site / "lab.html").write_bytes((ROOT / "web/lab.html").read_bytes())
    for name in ("LICENSE", "NOTICE", "AUTHORS.md", "CITATION.cff"):
        (site / name).write_bytes((ROOT / name).read_bytes())
    (site / ".nojekyll").touch()
    generate(site / "case")
    master = ROOT / "skills" / "mechanical-engineering-drawing"
    run = [sys.executable, "-B", str(master / "scripts/draw.py")]
    subprocess.run([*run, "demo", "--out", site / "workbench"], check=True)
    shaft = master / "assets/shaft"
    subprocess.run(
        [sys.executable, "-B", shaft / "make_step.py", site / "guide.step"], check=True
    )
    subprocess.run(
        [
            *run,
            "shaft",
            site / "guide.step",
            "--intent",
            shaft / "intent.json",
            "--out",
            site / "sleeve",
        ],
        check=True,
    )
    for folder in ["workbench", "sleeve"]:
        subprocess.run([*run, "verify", site / folder], check=True)
    print("Built", len(skills), "skills and", len(data), "searchable records.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    build(cli.parse_args().output)
