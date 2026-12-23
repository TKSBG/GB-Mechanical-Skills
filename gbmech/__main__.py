"""Run the offline catalog, annotated demonstration or a new part review."""
import argparse
import json
from pathlib import Path
import sys

from . import search


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["search"]:
        return search.main(sys.argv[2:])
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    sub.add_parser("search", help="Look up standards, handbooks and skills")
    for name, help_text in [
        ("shaft", "Dimension a supported shaft or sleeve from STEP and explicit intent"),
        ("audit-dxf", "Read back dimensions and compare against a projection"),
        ("demo", "Rebuild the DS-002 example from its verified input files"),
        ("part", "Propose projections and a candidate route for your STEP solid"),
        ("process", "Check an explicit plan and prepare process and inspection cards"),
    ]:
        command = sub.add_parser(name, help=help_text)
        if name == "shaft":
            command.add_argument("--intent", type=Path, required=True)
        if name == "audit-dxf":
            command.add_argument("--projection", type=Path)
        if name != "demo":
            command.add_argument("file", type=Path)
        command.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    try:
        if args.action == "audit-dxf":
            from .dxf_review import review
            r = review(args.file, args.out, projection=args.projection)
            print(json.dumps(r["summary"], ensure_ascii=False))
            return int(bool(r["issues"] or r["warnings"]))
        if args.action == "shaft":
            from .shaft import generate
            r = generate(args.file, args.intent, args.out)
            print(args.out / "drawing.dxf", r["dimension_count"], "dimensions")
            return 0
        if args.action == "process":
            from .process import generate
            result = generate(args.file, args.out)
            print(json.dumps({key: result[key] for key in ["release", "issues", "holds", "files"]},
                             ensure_ascii=False, indent=2))
            return 1 if result["issues"] else 0
        from .bundle import generate
        result = generate(args.out, getattr(args, "file", None))
        print(json.dumps({key: val for key, val in result.items() if key != "sha256"},
                         ensure_ascii=False, indent=2))
        print(args.out / "index.html")
    except (ValueError, OSError, RuntimeError) as exc:
        cli.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
