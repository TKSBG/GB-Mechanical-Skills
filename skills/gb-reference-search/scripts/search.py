"""Offline reference search, also shipped with the two lookup skills."""
import argparse
from datetime import date
import json
from pathlib import Path
import re
import sys
import unicodedata


def folder():
    here = Path(__file__).resolve().parent
    for path in (here / "data", here.parent / "assets", here.parent / "catalog"):
        if (path / "sources.json").is_file():
            return path
    raise FileNotFoundError("Missing sources.json. Extract the complete package.")


def records():
    result = []
    for filename in ("skills.json", "sources.json"):
        path = folder() / filename
        if path.exists():
            result.extend(json.loads(path.read_text(encoding="utf-8")))
    return result


def key(value):
    text = unicodedata.normalize("NFKC", str(value)).casefold()
    return re.sub(r"[\s_—–−/\-]+", "", text)


def applicability(item, on):
    if item["kind"] != "standard":
        return ""
    status = item["status"]
    effective = item["effective"]
    if item.get("published") and on < item["published"]:
        return "该日尚未发布"
    if effective and on < effective:
        return "该日尚未实施"
    if status == "即将实施":
        return "已到原定实施日，须查最新公告"
    if on != item.get("checked"):
        return "仅有快照，指定日状态需回查"
    return "快照时已废止" if status == "废止" else "快照时现行，仍须核对范围"


def search(query="", kind="", on=None):
    """AND across words, rank identifiers before partial title/keyword hits."""
    if kind not in ("", "standard", "skill", "handbook"):
        raise ValueError("kind must be standard, handbook or skill")
    on = date.fromisoformat(on).isoformat() if on else date.today().isoformat()
    tokens = [key(t) for t in query.split() if key(t)]
    result = []
    for row in records():
        if kind and row["kind"] != kind:
            continue
        ident = key(row["id"])
        name = key(row["title"])
        text = " ".join(key(row.get(k, "")) for k in (
            "id", "title", "en", "author", "topic", "isbn", "status", "use", "publisher"
        )) + " " + " ".join(map(key, row["tags"] + row.get("refs", [])))
        if not all(word in text for word in tokens):
            continue
        score = sum(4 if token in ident else 2 if token in name else 1 for token in tokens)
        if key(query) == ident:
            score += 20
        if row.get("status") == "现行":
            score += .2
        result.append((score, dict(row, as_of=on, note=applicability(row, on))))
    return [row for _, row in sorted(result, key=lambda v: -v[0])]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("terms", nargs="*")
    parser.add_argument("--kind", choices=["standard", "handbook", "skill"], default="")
    parser.add_argument("--date", help="YYYY-MM-DD, offline review hints only")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args(argv)
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    try:
        rows = search(" ".join(args.terms), args.kind, args.date)[:args.limit]
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    sys.stdout.reconfigure(encoding="utf-8")
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        for row in rows:
            print(" · ".join(filter(None, [row["id"], row["title"], row.get("status"),
                  row.get("effective"), row.get("checked"), row["note"]])))
            print(row["use"], row["url"], sep="\n")
    return 0 if rows else 1


if __name__ == "__main__":
    raise SystemExit(main())
