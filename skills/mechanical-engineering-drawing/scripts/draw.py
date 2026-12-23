"""Portable mechanical drawing and inspection tools. All outputs are for review."""

import argparse
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from gbmech import bundle, search
from gbmech.bundle import digest, save

ASSETS = HERE.parent / "assets"


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


def inventory(root):
    entries = {}
    for p in sorted(root.rglob("*")):
        if p.is_symlink():
            raise ValueError("Unexpected symbolic link")
        if p.is_file() and p != root / "review-manifest.json":
            entries[p.relative_to(root).as_posix()] = digest(p)
    return entries


def verify(root):
    original = read(root / "review-manifest.json")["sha256"]
    if not isinstance(original, dict) or "review.html" not in original:
        raise ValueError("Missing review index")
    actual = inventory(root)
    return sorted(
        k for k in set(original) | set(actual) if original.get(k) != actual.get(k)
    )


def blind(source, folder):
    if source.suffix.lower() != ".pdf" or b"%PDF-" not in source.read_bytes()[:1024]:
        raise ValueError("Expected a PDF file")
    folder.mkdir(parents=True)
    shutil.copyfile(source, folder / "sheet.pdf")
    shutil.copyfile(ASSETS / "preflight/blind-read.zh.md", folder / "readback.md")
    (folder / "prompt.txt").write_text(
        "请以独立机械审图员身份，仅据 sheet.pdf 填写 readback.md。声明能看到的资料和先验知识。"
        "逐视图复原特征、位置、数量、尺寸链、基准、几何公差的方向和作用对象、表面及技术要求。"
        "引用可见的图面位置和原文，区分明确、冲突、多解、缺失与无法看清。不可外查设计意图或补猜。"
        "末尾列出阻碍独立制造或检验的疑问。先封存读图记录，再由另一人比对设计输入。\n",
        encoding="utf8",
    )
    save(
        folder / "source.json",
        dict(sha256=digest(folder / "sheet.pdf"), read_completed=False),
    )


def inspect(source, out):
    from dimsift import __version__
    from dimsift.cli import outcome
    from dimsift.engine import inspect_pdf
    from dimsift.report import html_report

    report = inspect_pdf(source)
    report.update(version=__version__, exit_code=outcome(report))
    out.mkdir(exist_ok=True, parents=True)
    save(out / "pdf-review.json", report)
    (out / "pdf-review.html").write_text(
        html_report(source, report, "zh"), encoding="utf8"
    )
    return dict(
        status=report["exit_code"],
        pages=len(report["pages"]),
        candidates=sum(
            p["stats"]["line_ink_hits"] + p["stats"]["text_ink_hits"]
            for p in report["pages"]
        ),
    )


def trace_demo(out):
    from gbmech import balloons, first_article
    from analysis_tools import calculate
    from plot import render

    plan = out / "process-review.json"
    report = read(plan)
    first_article.prepare(plan, out)
    readings = first_article.check(plan, out / "first-article.csv", out)
    overlay = balloons.generate(out / "drawing.svg", out / "trace.json", out)
    render(out / "balloons.svg", out / "balloons.pdf")
    terms = {"C01": 1, "C03": -1, "C04": -1, "C05": -1, "C06": -1}
    values = {
        r["id"]: [float(r["lo"]), float(r["hi"])]
        for r in report["inspection"]
        if r["id"] in terms
    }
    request = dict(tool="stack", data=dict(variables=values, terms=terms))
    result = calculate(request)
    save(
        out / "chain.json",
        dict(
            feature="凸肩右壁至槽左壁的派生距离，仅作校核",
            request=request,
            analysis=result,
        ),
    )
    return dict(
        inspection=readings["counts"],
        balloons=overlay["coverage"],
        process_issues=report["issues"],
        holds=overlay["holds"],
        distance_mm=[result["result"][k] for k in ("minimum", "maximum")],
    )


def produce(args, out):
    from gbmech import dxf_review
    from plot import render
    from overview import page

    if args.action == "shaft":
        from gbmech import shaft, route

        model = shaft.generate(args.file, args.intent, out)
        save(out / "route.json", route.suggest(model))
    else:
        bundle.generate(out, getattr(args, "file", None))
    audit = dxf_review.review(
        out / "drawing.dxf", out, projection=out / "projection.json"
    )
    render(out / "drawing.svg", out / "drawing.pdf")
    status = inspect(out / "drawing.pdf", out)
    blind(out / "drawing.pdf", out / "blind")
    result = dict(mode=args.action, release=False, dxf=audit["summary"], pdf=status)
    if args.action == "demo":
        result.update(trace_demo(out))
    page(out, result)
    save(out / "review-manifest.json", dict(result, sha256=inventory(out)))
    return result


def options():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    commands = {
        "search": "Search the local reference and skill index",
        "demo": "Rebuild DS-002/B with shop cards, audit and blank first-article records",
        "part": "Propose four views and routing from a single STEP solid",
        "shaft": "Dimension a supported shaft or sleeve with explicit design requirements",
        "audit-dxf": "Review DXF entities with an optional projection or requirements file",
        "inspect": "Inspect a plotted PDF for potential text and line interference",
        "blind": "Prepare a neutral PDF package for a separate reader",
        "process": "Check an explicit process plan and render the cards",
        "prepare": "Make a blank first-article CSV from process-review.json",
        "check": "Check measurements in a completed CSV against process-review.json",
        "calc": "Evaluate one tolerance, metrology or sensitivity JSON example",
        "compare": "Compare selected descriptors of two STEP solids",
        "verify": "Compare the review folder against its original file hashes",
    }
    for key, label in commands.items():
        c = sub.add_parser(key, help=label, description=label)
        if key not in ("demo", "search"):
            c.add_argument("file", type=Path)
        if key == "shaft":
            c.add_argument("--intent", required=True, type=Path)
        if key == "audit-dxf":
            c.add_argument("--projection", type=Path)
        if key == "check":
            c.add_argument("csv", type=Path)
        if key == "compare":
            c.add_argument("after", type=Path)
        if key not in ("calc", "verify", "compare", "search"):
            c.add_argument("--out", type=Path, required=True, help="Fresh folder")
    return cli


def execute(a, out):
    if a.action in {"shaft", "demo", "part"}:
        result = produce(a, out)
        return result, int(
            bool(
                result["dxf"]["issues"]
                or result.get("holds")
                or result.get("process_issues")
            )
        )
    if a.action == "inspect":
        status = inspect(a.file, out)
        return status, status["status"]
    if a.action == "blind":
        blind(a.file, out)
        return dict(read_completed=False), 0
    if a.action == "audit-dxf":
        from gbmech.dxf_review import review

        r = review(a.file, out, projection=a.projection)
        return r["summary"], int(bool(r["issues"] or r["warnings"]))
    if a.action == "process":
        from gbmech.process import generate

        r = generate(a.file, out)
        return {k: r[k] for k in ("release", "issues", "holds", "files")}, int(
            bool(r["issues"])
        )
    from gbmech import first_article

    if a.action == "prepare":
        return first_article.prepare(a.file, out), 0
    r = first_article.check(a.file, a.csv, out)
    return dict(release=False, counts=r["counts"]), int(
        any(r["counts"][k] for k in ("outside", "pending", "uncertain"))
    )


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["search"]:
        return search.main(sys.argv[2:])
    cli = options()
    a = cli.parse_args()
    try:
        if a.action == "verify":
            changed = verify(a.file)
            result, code = dict(changed=changed), int(bool(changed))
        elif a.action in ("compare", "calc"):
            from analysis_tools import calculate, compare

            result = (
                calculate(read(a.file))
                if a.action == "calc"
                else compare(a.file, a.after)
            )
            code = 0
        else:
            if a.out.exists() or a.out.is_symlink():
                raise FileExistsError("Choose a fresh output directory")
            a.out.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=a.out.parent) as tmp:
                out = Path(tmp) / "review"
                result, code = execute(a, out)
                if (out / "review.html").is_file():
                    result["open"] = str(a.out / "review.html")
                out.rename(a.out)
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
        return code
    except (
        OSError,
        ImportError,
        ValueError,
        RuntimeError,
        ArithmeticError,
        KeyError,
        TypeError,
        IndexError,
    ) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
