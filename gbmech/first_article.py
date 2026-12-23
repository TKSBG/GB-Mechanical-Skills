"""Create and check a one-piece first-article worksheet. Review only."""
import argparse
import csv
from datetime import date
from decimal import Decimal as D, localcontext
import hashlib
import io
import json
from pathlib import Path
import re

from .process import csv_cell, decode, read_limits, require, text

TEMPLATE = "first-article.csv"
RESULT = "first-article-review.json"
FIXED = (
    "图号", "版次", "工艺报告SHA256", "编号", "特性", "位置", "完成工序", "图样要求",
    "单位", "下界", "上界", "基准", "检验方法",
)
FIELDS = (
    "工件号", "数据来源", "测得值", "扩展不确定度", "不确定度依据", "温度°C",
    "量具编号", "校准依据", "测点与条件", "原始记录", "检验员", "检验日期",
)
RULE = "对称扩展区间包含法（示例假设）。形状、跳动和 Ra 的物理下界为零。"
KINDS_ONE_SIDED = {"flatness", "cylindricity", "runout", "roughness"}


def _decimal(value, label):
    require(re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,12})?", value), f"Invalid decimal {label}")
    return D(value)


def _baseline(report):
    """Keep the original report as the authority. Never trust limits from a returned CSV."""
    raw = Path(report).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    data = decode(raw)
    try:
        require(data["status"] == "review-only" and data["release"] is False, "Review report expected")
        drawing, revision = text(data["drawing"]), text(data["revision"])
        require(isinstance(data["holds"], list) and isinstance(data["issues"], list), "Missing review notes")
        marks, controls, baseline = set(), set(), []
        for row in data["inspection"]:
            mark, ident = text(row["mark"]), text(row["id"])
            require(mark not in marks and (mark == ident or re.fullmatch(
                re.escape(ident) + r"\.[0-9]+", mark)), f"Duplicate or inconsistent mark {mark}")
            marks.add(mark)
            controls.add(ident)
            require(text(row["owner"]) == data["owners"][ident], f"Invalid owner {mark}")
            lo, hi, datum = read_limits(row["kind"], row["raw"])
            expected_unit = "μm" if row["kind"] == "roughness" else "mm"
            require((lo, hi, datum, expected_unit) == (
                _decimal(row["lo"], mark), _decimal(row["hi"], mark), row["datum"], row["unit"]
            ), f"Limits, datum or unit inconsistent with callout {mark}")
            fixed = (
                drawing, revision, digest, mark, text(row["name"]), text(row["surface"]),
                row["owner"], row["raw"], row["unit"], row["lo"], row["hi"], datum, text(row["method"]),
            )
            baseline.append((row, list(map(csv_cell, fixed))))
        require(marks and controls == set(data["owners"]), "Incomplete control coverage")
    except (KeyError, TypeError, AttributeError, IndexError) as exc:
        raise ValueError("Expected a valid process-review.json") from exc
    return data, digest, baseline


def prepare(report: Path, output: Path) -> dict:
    """Create a separate blank CSV. One immutable row for each inspection position."""
    data, digest, baseline = _baseline(report)
    folder = Path(output)
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / TEMPLATE).open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(FIXED + FIELDS)
        for _, fixed in baseline:
            writer.writerow(fixed + [""] * len(FIELDS))
    return dict(release=False, files=[TEMPLATE], drawing=data["drawing"], revision=data["revision"],
                report_sha256=digest, rows=len(baseline))


def _evaluate(row, cells):
    """Interval classification and completeness are deliberately independent."""
    mark = row["mark"]
    values = {}
    for field, cell in zip(FIELDS, cells):
        require(not cell or cell.isprintable(), f"Invalid characters at {mark} {field}")
        cell = cell.strip()
        if field not in ("测得值", "扩展不确定度", "温度°C"):
            require(not cell.startswith(("=", "+", "@", "-")), f"Invalid text at {mark} {field}")
        values[field] = cell

    require(values["数据来源"] in ("", "实测", "模拟"), f"Choose 实测 or 模拟 at {mark}")
    if stamp := values["检验日期"]:
        require(date.fromisoformat(stamp).isoformat() == stamp, f"Use YYYY-MM-DD at {mark}")
    if temp := values["温度°C"]:
        require(_decimal(temp, mark) >= D("-273.15"), f"Invalid temperature at {mark}")
    measured = values["测得值"]
    uncertainty = values["扩展不确定度"]
    if measured:
        y = _decimal(measured, mark)
        require(y >= 0, f"Negative physical measurement at {mark}")
    if uncertainty:
        u = _decimal(uncertainty, mark)
        require(u > 0, f"Positive expanded uncertainty required at {mark}")

    missing = [name for name, value in values.items() if not value]
    result = dict(mark=mark, unit=row["unit"], missing=missing,
                  interval=None, interval_result=None, status="pending")
    if measured and uncertainty:
        with localcontext() as ctx:
            ctx.prec = 32
            left, right = y - u, y + u
        if row["kind"] in KINDS_ONE_SIDED:
            left = max(D(0), left)
        lo, hi = D(row["lo"]), D(row["hi"])
        if lo <= left and right <= hi:
            relation = "within"
        elif right < lo or left > hi:
            relation = "outside"
        else:
            relation = "uncertain"
        result.update(interval=[format(left, "f"), format(right, "f")], interval_result=relation)
        if not missing:
            result["status"] = relation
    return result, values["工件号"], values["数据来源"]


def check(report: Path, csv_path: Path, output: Path) -> dict:
    """Validate a completed copy or enumerate missing evidence. Never issue a release."""
    data, digest, baseline = _baseline(report)
    raw = Path(csv_path).read_bytes()
    try:
        rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True))
    except (UnicodeError, csv.Error) as exc:
        raise ValueError("Expected UTF-8 CSV") from exc
    require(len(rows) == 1 + len(baseline), "Unexpected row count")
    require(rows[0] == list(FIXED + FIELDS), "Header changed")
    pieces, sources, results = set(), set(), []
    counts = dict(pending=0, within=0, outside=0, uncertain=0)
    for (row, fixed), cells in zip(baseline, rows[1:]):
        require(len(cells) == len(rows[0]) and cells[:len(FIXED)] == fixed,
                f"Changed requirement, order or column count at {row['mark']}")
        finding, piece, source = _evaluate(row, cells[len(FIXED):])
        if piece:
            pieces.add(piece)
        if source:
            sources.add(source)
        results.append(finding)
        counts[finding["status"]] += 1
    require(len(pieces) <= 1 and len(sources) <= 1, "Mixed pieces or sources")
    result = dict(
        release=False, files=[RESULT], rule=RULE, drawing=data["drawing"], revision=data["revision"],
        report_sha256=digest, csv_sha256=hashlib.sha256(raw).hexdigest(),
        piece=next(iter(pieces), None), source=next(iter(sources), None),
        counts=counts, rows=results, process_holds=data["holds"], process_issues=data["issues"],
    )
    encoded = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False, default=str)
    folder = Path(output)
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / RESULT).open("x", encoding="utf8", newline="\n") as stream:
        stream.write(encoded + "\n")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    groups = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "check"):
        sub = groups.add_parser(name)
        sub.add_argument("report", type=Path)
        if name == "check":
            sub.add_argument("csv_path", type=Path)
        sub.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "prepare":
            result = prepare(args.report, args.out)
        else:
            result = check(args.report, args.csv_path, args.out)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps({k: v for k, v in result.items() if k not in ("rows", "process_holds", "process_issues")}))
    counts = result.get("counts", {})
    return int(any(counts.get(k, 0) for k in ("pending", "outside", "uncertain")))


if __name__ == "__main__":
    raise SystemExit(main())
