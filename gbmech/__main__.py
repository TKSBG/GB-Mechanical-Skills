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
        ("demo", "Rebuild the DS-002 example from its verified input files"),
        ("part", "Propose projections and a candidate route for your STEP solid"),
        ("process", "Check an explicit plan and prepare process and inspection cards"),
    ]:
        command = sub.add_parser(name, help=help_text)
        if name != "demo":
            command.add_argument("file", type=Path)
        command.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    try:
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
