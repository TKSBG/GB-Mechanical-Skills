"""Prepare review-only operation cards from explicit, versioned design inputs."""

import csv
import hashlib
import json
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path

from .process_print import render
from .process_stages import stages

D = Decimal
NUMBER = r"[0-9]{1,9}(?:\.[0-9]{1,6})?"
FILES = [
    "process.html",
    "operations.csv",
    "inspection.csv",
    "coordinates.csv",
    "allowances.csv",
    "process-review.json",
]


def require(ok, context):
    if not ok:
        raise ValueError(context)


def text(x):
    require(isinstance(x, str) and x.strip() and x.isprintable(), "Expected nonempty text")
    return x


def number(x):
    require(type(x) in (int, D) and re.fullmatch("-?" + NUMBER, str(x)), "Invalid dimension")
    return D(x)


def fmt(x):
    return format(x, "f").rstrip("0").rstrip(".") if x % 1 else str(int(x))


def unique(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, f"Duplicate key {key}")
        obj[key] = value
    return obj


def decode(blob):
    return json.loads(
        blob.decode("utf-8-sig"),
        parse_float=D,
        object_pairs_hook=unique,
        parse_constant=lambda s: number(s),
    )


def names(ids, context):
    require(
        isinstance(ids, list) and all(text(k) for k in ids) and len(set(ids)) == len(ids),
        f"Invalid or repeated IDs in {context}",
    )
    return set(ids)


def sources(root, plan):
    require(
        type(plan["schema"]) is int and plan["schema"] == 1 and plan["release"] is False,
        "Review-only schema 1 required",
    )
    src = plan["sources"]
    require(set(src) == {"model", "drawing", "requirements"}, "Missing source evidence")
    expected = {"model": {".step", ".stp"}, "drawing": {".pdf"}, "requirements": {".json"}}
    for role, (name, digest) in src.items():
        require(
            re.fullmatch(r"[^\\/:.][^\\/:]*", text(name)) and Path(name).suffix.lower() in expected[role],
            "Unsafe source name or wrong type",
        )
        source = root / name
        require(
            source.is_file() and not source.is_symlink() and source.resolve().parent == root,
            f"Missing local source {name}",
        )
        with source.open("rb") as stream:
            h = hashlib.sha256()
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                h.update(block)
        require(source.stat().st_size and h.hexdigest() == digest, f"Source hash mismatch {name}")
        if role == "requirements":
            blob = source.read_bytes()
            require(hashlib.sha256(blob).hexdigest() == digest, "Requirements changed during review")
            req = decode(blob)
    for key in ("drawing", "revision"):
        require(text(req[key]) == plan[key], f"Wrong {key}")
    require(
        req["units"] == "mm" and req["source"] == src["drawing"][0],
        "Expected millimetres and matching drawing filename",
    )
    require(req.get("measurements") is None, "Blank first article template required")
    text(req["part"])
    text(req["material"])
    return req


def read_limits(kind, raw):
    """Deliberately narrow grammar. Unsupported callouts require separate review."""
    raw = text(raw).strip()
    n = "(" + NUMBER + ")"
    if kind in {"od", "bore", "length"}:
        if match := re.fullmatch(n + r"\s*±\s*" + n, raw):
            nominal, delta = map(D, match.groups())
            lo, hi = nominal - delta, nominal + delta
        else:
            require(kind != "length", "Axial coordinates require explicit symmetric nominal sizes")
            match = re.fullmatch(n + r"\s*–\s*" + n, raw)
            require(match, f"Unsupported limits {raw}")
            lo, hi = map(D, match.groups())
        require(0 < lo <= hi, f"Invalid limits {raw}")
        return lo, hi, ""
    if kind in {"cylindricity", "flatness", "roughness"}:
        match = re.fullmatch((r"Ra\s*" if kind == "roughness" else "") + n, raw)
        require(match and D(match[1]) > 0, f"Invalid form or finish {raw}")
        return D(0), D(match[1]), ""
    if kind == "runout":
        match = re.fullmatch(n + r"\s*对\s*([A-Z])", raw)
        require(match and D(match[1]) > 0, f"Invalid runout {raw}")
        return D(0), D(match[1]), match[2]
    raise ValueError(f"Unsupported characteristic {kind}")


def controls(plan, req):
    rows = {}
    for series, key in (("D", "map_checks"), ("C", "inspection")):
        require(isinstance(req[key], list), f"Expected array {key}")
        for i, row in enumerate(req[key], 1):
            ident = f"{series}{i:02d}"
            if series == "D":
                index, name, raw = row
                require(index == f"{i:02d}", "Map numbering changed")
            else:
                name, raw, _ = row
            kind, check = plan["controls"][ident]
            lo, hi, datum = read_limits(kind, raw)
            rows[ident] = dict(
                id=ident,
                name=text(name),
                kind=kind,
                method=text(check),
                raw=raw,
                lo=lo,
                hi=hi,
                datum=datum,
                unit="μm" if kind == "roughness" else "mm",
            )
    require(rows and set(rows) == set(plan["controls"]), "Control inventory mismatch")
    for key, row in rows.items():
        if row["kind"] == "roughness" and row["name"].startswith("其余"):
            require(key in plan.get("instances", {}), f"List individual surfaces for {key}")
    for key, surfaces in plan.get("instances", {}).items():
        require(rows[key]["kind"] == "roughness" and names(surfaces, key), f"Missing surface list {key}")
    return rows


def routing(plan, rows, req):
    refs = plan["references"]
    require({r[0] for r in req.get("references", [])} <= refs.keys(), "Missing named reference")
    for ref, (feature, note) in refs.items():
        require(feature in rows and text(note) and text(ref), "Unmapped reference")
    ops = plan["operations"]
    require(isinstance(ops, list) and len(ops) >= 2, "A route and a final inspection are required")
    active, owners, order = set(), {}, {}
    for i, op in enumerate(ops):
        code = op["id"]
        require(re.fullmatch("OP[0-9]{2,4}", code) and code not in order, "Invalid operation ID")
        order[code] = i
        for key in ("name", "equipment", "why", "setup", "out"):
            text(op[key])
        require(
            isinstance(op["steps"], list) and op["steps"] and all(map(text, op["steps"])),
            f"Missing steps {code}",
        )
        uses = names(op["uses"], code)
        new_refs = names(op["establish"], code)
        create = names(op["creates"], code)
        repeat = names(op["recheck"], code)
        require(uses <= active and new_refs <= refs.keys() - active, f"Reference order {code}")
        require(create <= rows.keys() - owners.keys(), f"Unknown or repeated control {code}")
        require(repeat <= owners.keys(), f"Recheck before creation {code}")
        owners.update(dict.fromkeys(op["creates"], code))
        for ref in new_refs:
            require(refs[ref][0] in owners, f"Reference not established {ref}")
        for ident in create | repeat:
            datum = rows[ident]["datum"]
            require(not datum or datum in uses, f"{code} requires datum {datum} for {ident}")
        active.update(new_refs)
    require(active == refs.keys(), "Unestablished references")
    require(owners.keys() == rows.keys(), "Controls missing from operations")
    require(set(ops[-1]["recheck"]) == rows.keys(), "Incomplete final inspection")
    return owners, order


def evaluate(terms, rows):
    lo = hi = D(0)
    for key, sign in terms.items():
        row = rows[key]
        require(row["kind"] == "length" and abs(sign) <= 1, "Expected a signed linear term")
        a, b = sign * row["lo"], sign * row["hi"]
        lo, hi = lo + min(a, b), hi + max(a, b)
    return lo, hi


def formula(terms):
    expr = "".join(("+" if val > 0 else "-") + key for key, val in terms.items() if val)
    return expr.lstrip("+") or "0"


def coordinates(plan, rows, req):
    """Outward-positive Z from each face. Combine common terms before bounding."""
    if plan["axis"] is None:
        return []
    ax, nominal = plan["axis"], req["nominal_mm"]
    span, bore = ax["span"], ax["bore"]
    length, hole = number(nominal["length"]), number(nominal["bore"])
    require(
        rows[span]["kind"] == "length"
        and rows[span]["lo"] <= length <= rows[span]["hi"]
        and rows[bore]["kind"] == "bore"
        and rows[bore]["lo"] <= hole <= rows[bore]["hi"],
        "Nominal axial length or bore mismatch",
    )
    stations, segments = ax["stations"], ax["segments"]
    require(
        len(stations) == len(segments) + 1 == len(nominal["steps"]) + 1 and len(segments) > 0,
        "Station/segment count mismatch",
    )
    require(
        names(segments, "axis") == {k for k, v in rows.items() if v["kind"] == "od"},
        "Missing outside diameter",
    )
    names([r[0] for r in stations], "stations")
    require(not stations[0][1] and stations[-1][1] == [span], "Invalid end faces")
    points = []
    used = set()
    for name, terms, left, right in stations:
        expr = Counter()
        for term in terms:
            key = term.removeprefix("-")
            require(key not in expr, f"Repeated station term {key}")
            expr[key] = -1 if term.startswith("-") else 1
            used.add(key)
        s, z = number(left), number(right)
        pos = evaluate(expr, rows)
        opposite = expr.copy()
        opposite.subtract({span: 1})
        rev = evaluate(opposite, rows)
        require(
            s == (pos[0] + pos[1]) / 2 and s - length == z == (rev[0] + rev[1]) / 2,
            f"Station witness differs at {name}",
        )
        points.append((name, expr, s, z, pos, rev))
    require(used == {k for k, row in rows.items() if row["kind"] == "length"}, "Unmapped axial control")
    result = []
    for i, ident in enumerate(segments):
        a, b = points[i : i + 2]
        feature = rows[ident]
        diameter = number(nominal["steps"][i])
        require(
            feature["lo"] <= diameter <= feature["hi"] and feature["lo"] > rows[bore]["hi"],
            f"Diameter or wall conflict {ident}",
        )
        width = b[1].copy()
        width.subtract(a[1])
        lo, hi = evaluate(width, rows)
        require(lo > 0, f"Overlapping stations at {ident}")
        result.append(
            dict(
                id=ident,
                name=feature["name"],
                start=a[0],
                end=b[0],
                x=diameter,
                s0=a[2],
                s1=b[2],
                zl0=-a[2],
                zl1=-b[2],
                zr0=a[3],
                zr1=b[3],
                chain=formula(width),
                width=b[2] - a[2],
                lo=lo,
                hi=hi,
                left_end=[-b[4][1], -b[4][0]],
                right_end=b[5],
            )
        )
    return result


def allowances(plan, rows, owners, order):
    result, issues, seen = [], [], set()
    require(isinstance(plan["allowances"], list), "Expected an allowances array")
    for item in plan["allowances"]:
        source, target = item["from"], item["target"]
        require(
            target not in seen and order[source] < order[owners[target]],
            f"Invalid allowance order {target}",
        )
        seen.add(target)
        row = rows[target]
        a, b = map(number, item["interval"])
        loss, want = number(item["loss"]), number(item["minimum"])
        require(0 < a <= b and min(loss, want) >= 0, f"Invalid stock limits {target}")
        kind = row["kind"]
        require(kind in {"od", "bore", "length"}, f"Not a dimensional control {target}")
        divisor = 2 if kind in {"od", "bore"} else 1
        direction = item.get("direction")
        if kind == "length":
            require(direction in {"increase", "decrease"}, "One-face direction required")
        else:
            require(direction is None, "Diameter direction follows its feature type")
        if kind == "od" or direction == "decrease":
            lo, hi = a - row["hi"], b - row["lo"]
        else:
            lo, hi = row["lo"] - b, row["hi"] - a
        lo, hi = lo / divisor - loss, hi / divisor + loss
        if lo < want:
            issues.append(f"{target} 单边余量下界比假设需求少 {fmt(want - lo)} mm")
        result.append(
            dict(
                id=target,
                name=row["name"],
                source=source,
                owner=owners[target],
                a=a,
                b=b,
                final=row["raw"],
                loss=loss,
                minimum=want,
                lo=lo,
                hi=hi,
                margin=lo - want,
                kind=direction or kind,
                basis=text(item["basis"]),
            )
        )
    return result, issues


def inspect_rows(plan, rows, owners):
    result = []
    for code, row in rows.items():
        surfaces = plan.get("instances", {}).get(code)
        for i, surface in enumerate(surfaces or [row["name"]], 1):
            key = f"{code}.{i:02d}" if surfaces else code
            result.append(dict(row, mark=key, surface=surface, owner=owners[code]))
    return result


def csv_cell(value):
    if isinstance(value, D):
        return fmt(value)
    s = str(value)
    return "'" + s if s.lstrip().startswith(("=", "-", "+", "@")) else s


def tables(ctx):
    plan = ctx["plan"]
    yield "operations.csv", "工序 名称 设备候选 选择依据 装夹 已用基准 建立基准 工步 本序完成 复查 转序要求", [
        [
            o["id"],
            o["name"],
            o["equipment"],
            o["why"],
            o["setup"],
            "、".join(o["uses"]),
            "、".join(o["establish"]),
            " / ".join(o["steps"]),
            "、".join(o["creates"]),
            "、".join(o["recheck"]),
            o["out"],
        ]
        for o in plan["operations"]
    ]
    yield "inspection.csv", "编号 特性 检查位置 要求 单位 方法 完成工序 终检工序 实测值 仪器编号 原始记录 判定 复核", [
        [
            r["mark"],
            r["name"],
            r["surface"],
            r["raw"],
            r["unit"],
            r["method"],
            r["owner"],
            plan["operations"][-1]["id"],
            "",
            "",
            "",
            "",
            "",
        ]
        for r in ctx["inspection"]
    ]
    yield "coordinates.csv", "编号 区段 起面 止面 X直径 Z左起 Z左止 Z右起 Z右止 尺寸链 宽 宽度下界 宽度上界", [
        [r[k] for k in "id name start end x zl0 zl1 zr0 zr1 chain width lo hi".split()]
        for r in ctx["coordinates"]
    ]
    yield "allowances.csv", "编号 特征 来自 去向 类型 上序下界 上序上界 终态要求 单边损失 单边需求 可用下界 可用上界 裕量 假设依据", [
        [r[k] for k in "id name source owner kind a b final loss minimum lo hi margin basis".split()]
        for r in ctx["allowances"]
    ]


def prepare(path):
    blob = path.read_bytes()
    plan = decode(blob)
    req = sources(path.resolve().parent, plan)
    rows = controls(plan, req)
    owners, order = routing(plan, rows, req)
    positions = coordinates(plan, rows, req)
    stock, issues = allowances(plan, rows, owners, order)
    holds = plan["holds"]
    require(
        isinstance(holds, dict)
        and {"stock", "heat", "setup", "capability", "inspection"} <= holds.keys()
        and all(map(text, holds.values())),
        "Document the five review holds",
    )
    return dict(
        plan=plan,
        plan_sha256=hashlib.sha256(blob).hexdigest(),
        req=req,
        owners=owners,
        coordinates=positions,
        allowances=stock,
        inspection=inspect_rows(plan, rows, owners),
        issues=issues,
        holds=list(holds.values()),
    )


def generate(plan: Path, output: Path) -> dict:
    """Check the plan before opening any output. Existing files are preserved."""
    output = Path(output)
    try:
        ctx = prepare(Path(plan))
        diagram = stages(ctx, fmt)
    except (TypeError, KeyError, IndexError, AttributeError) as exc:
        raise ValueError(f"Missing or malformed process field {exc}") from exc
    data = ctx["plan"]
    result = {k: v for k, v in ctx.items() if k not in {"plan", "req"}}
    files = FILES + (["stages.svg"] if diagram else [])
    result.update(
        release=False,
        drawing=data["drawing"],
        revision=data["revision"],
        status="review-only",
        sources=data["sources"],
        files=files,
    )
    # Exact decimal strings survive a JSON round trip without floating point drift.
    serialized = json.dumps(result, ensure_ascii=False, indent=2, default=fmt) + "\n"
    html = render(ctx, fmt, diagram)
    output.mkdir(parents=True, exist_ok=True)
    for name in files:
        if (output / name).exists() or (output / name).is_symlink():
            raise FileExistsError(f"Choose a fresh output location for {name}")
    with (output / FILES[0]).open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(html)
    if diagram:
        with (output / "stages.svg").open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(diagram)
    for name, header, records in tables(ctx):
        with (output / name).open("x", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["图号", "版次", "用途", *header.split()])
            for row in records:
                writer.writerow(map(csv_cell, [data["drawing"], data["revision"], "教学审查", *row]))
    with (output / FILES[-1]).open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(serialized)
    return json.loads(serialized)
