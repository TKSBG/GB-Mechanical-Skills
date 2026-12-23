"""DS-002/B inspection overlay. Coordinates are paper mm, y increasing down."""
import csv
import hashlib
import json
import math
import re
from pathlib import Path
from xml.etree import ElementTree as ET

from . import process


# Each entry pairs a circle centre with a leader endpoint just shy of its callout.
POSITIONS = {
    "C01": ((151, 29), (160, 35)),
    "C02": ((89, 72), (89, 77)),
    "C03": ((112, 49), (112, 57)),
    "C04": ((167, 72), (167, 77)),
    "C05": ((257.5, 49), (257.5, 57)),
    "C06": ((252, 73), (252, 80)),
    "C07": ((48.5, 124), (49.6, 129.8)),
    "C08": ((174, 148), (166.5, 148)),
    "C09": ((136, 196), (127, 196)),
    "C10": ((311, 203), (302, 203)),
    "C11": ((216, 148), (207.6, 146)),
    "C12": ((94.5, 96), (94.5, 105)),
    "C13": ((260.5, 96), (260.5, 104)),
    "C14": ((377.5, 221), (377.5, 230)),
    "D01": ((32.5, 124), (35, 129.8)),
    "D02": ((308, 62), (308, 71)),
    "D03": ((393.5, 126), (396.5, 134.2)),
    "D04": ((217, 198), (209.2, 198)),
    "D05": ((243, 196), (243, 187)),
    "D06": ((282.5, 124), (285, 129.8)),
}
RADIUS = 4.6
MARGIN = 0.8
INK = "#006778"
# Freeze the approved graphic, including text, orientation and group membership.
# Independent top-level projected edges may be emitted in a different order.
SHEET = "7e540e5fb2db14b0a468524711cab8ef8b270474a924021457ae8c8c32d6857f"
NS = "{http://www.w3.org/2000/svg}"


def _sheet(source):
    if "<!" in source or "<?" in source:
        raise ValueError("Use the original DS-002/B drawing.svg")
    try:
        root = ET.fromstring(source)
    except ET.ParseError as exc:
        raise ValueError("Invalid drawing SVG") from exc
    if root.tag != NS + "svg" or root.attrib != {
        "viewBox": "0 0 420 297", "width": "420mm", "height": "297mm"
    } or len(root) < 3 or root[2].tag != NS + "rect":
        raise ValueError("Expected DS-002/B A3 landscape")

    def canonical(e):
        return [e.tag, e.attrib, (e.text or "").strip(), [canonical(c) for c in e]]

    records = sorted(json.dumps(canonical(e), sort_keys=True) for e in root)
    if hashlib.sha256(json.dumps(records).encode()).hexdigest() != SHEET:
        raise ValueError("Unrecognized DS-002/B layout or drawing revision")
    return root


def _links(blob):
    from .bundle import sample
    context = process.prepare(sample() / "plan.json")
    checks = {r["mark"]: r for r in context["inspection"]}
    data = process.decode(blob)
    if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
        raise ValueError("Invalid trace")
    rows = {}
    handles = set()
    for r in data:
        key = r.get("id")
        if not isinstance(key, str) or key not in POSITIONS or key in rows:
            raise ValueError(f"Unknown or repeated control {key}")
        match = [c for c in checks.values() if c["id"] == key]
        c = match[0]
        expected = dict(id=key, title=c["name"], raw=c["raw"], unit=c["unit"],
                        method=c["method"], datum=c["datum"], operation=c["owner"],
                        checks=[v["mark"] for v in match])
        if {k: v for k, v in r.items() if k != "handles"} != expected:
            raise ValueError(f"Wrong DS-002/B process or inspection mapping {key}")
        refs = r.get("handles")
        if not isinstance(refs, list) or not refs:
            raise ValueError(f"Missing DXF handle {key}")
        for h in refs:
            if not isinstance(h, str) or not re.fullmatch("[1-9A-F][0-9A-F]*", h) or h in handles:
                raise ValueError(f"Invalid or repeated DXF handle {key}")
            handles.add(h)
        rows[key] = r
    if rows.keys() != POSITIONS.keys():
        raise ValueError("Missing controls " + ", ".join(sorted(POSITIONS.keys() - rows.keys())))
    return rows, checks


def _point(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = dx * dx + dy * dy
    if not d:
        return math.dist(p, a)
    t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / d
    t = min(1, max(0, t))
    return math.dist(p, (a[0] + t * dx, a[1] + t * dy))


def _side(a, b, c):
    return (b[0]-a[0]) * (c[1]-a[1]) - (b[1]-a[1]) * (c[0]-a[0])


def _gap(first, second):
    """Signed clearance between two stroked segments, including solid discs."""
    a, b, r = first
    c, d, s = second
    if _side(a, b, c) * _side(a, b, d) < 0 and _side(c, d, a) * _side(c, d, b) < 0:
        return -r - s
    return min(_point(a, c, d), _point(b, c, d), _point(c, a, b), _point(d, a, b)) - r - s


def _obstacles(root):
    for i, e in enumerate(root.iter()):
        kind = e.tag.removeprefix(NS)
        w = float(e.get("stroke-width", 0)) / 2
        label = f"{kind}#{i}"
        if kind in ("polyline", "polygon"):
            pts = [tuple(map(float, p.split(","))) for p in e.get("points").split()]
            if kind == "polygon":
                pts.append(pts[0])
            for a, b in zip(pts, pts[1:]):
                yield label, (a, b, w)
        elif kind == "circle":
            center = float(e.get("cx")), float(e.get("cy"))
            yield label, (center, center, float(e.get("r")) + w)
        elif kind == "text":
            x, y, angle, sx, _ = map(float, re.findall(r"-?\d+(?:\.\d+)?", e.get("transform")))
            h = float(e.get("font-size"))
            # Bound the ink with a padded segment. CJK and wide glyphs use a full em.
            span = sx * h * sum(0.62 if c in "0123456789. +-±−" else 1 for c in e.text)
            start = 0 if e.get("text-anchor") == "start" else -span / 2
            if angle == -90:
                a, b = (x, y-start), (x, y-start-span)
            else:
                a, b = (x+start, y), (x+start+span, y)
            yield label + " " + e.text, (a, b, h * 0.56)


def _marks(center, end):
    ratio = RADIUS / math.dist(center, end)
    start = tuple(round(a + (b-a) * ratio, 5) for a, b in zip(center, end))
    return (center, center, RADIUS + .18), (start, end, .13)


def _overlay(key, marks):
    ((x, y), _, _), ((a, b), (u, v), _) = marks
    return (
        f'<g id="balloon-{key}">\n'
        f'<circle cx="{x}" cy="{y}" r="{RADIUS}" fill="none" stroke="{INK}" stroke-width="0.36"/>\n'
        f'<polyline points="{a},{b} {u},{v}" fill="none" stroke="{INK}" stroke-width="0.26"/>\n'
        f'<text transform="translate({x} {y}) rotate(0) scale(0.84 1)" font-size="3.6" '
        f'text-anchor="middle" dominant-baseline="central">{key}</text>\n</g>\n'
    )


def generate(svg: Path, trace: Path, output: Path) -> dict:
    """Make a separate inspection sheet. Never change the original drawing."""
    original, blob = Path(svg).read_bytes(), Path(trace).read_bytes()
    source = original.decode("utf-8-sig").replace("\r\n", "\n")
    root = _sheet(source)
    rows, checks = _links(blob)
    for group in root.findall(NS + "g"):
        key = group.get("id")
        # In draw_sheet each linear dimension owns a single DXF DIMENSION.
        # The non-dimensional symbols own one handle per drawn entity.
        expected = 1 if key.startswith("D") or key <= "C07" else len(group) - 1
        if len(rows[key]["handles"]) != expected:
            raise ValueError(f"Incomplete DXF link count {key}")
    obstacles = list(_obstacles(root))
    marks = {k: _marks(*coords) for k, coords in POSITIONS.items()}
    items, blocked = [], []
    for key, pair in marks.items():
        other = [(k, part) for k, shapes in marks.items() if k != key for part in shapes]
        gap, near = min((_gap(part, shape), label)
                        for part in pair for label, shape in obstacles + other)
        if gap < MARGIN:
            blocked.append(key)
        items.append(dict(rows[key], center_mm=list(pair[0][0]), end_mm=list(pair[1][1]),
                          nearest=near, clearance_mm=round(gap, 4), blocked=gap < MARGIN))
    drawing = source.rsplit("</svg>", 1)[0] + "".join(
        _overlay(k, pair) for k, pair in marks.items()
    ) + "</svg>\n"
    seen = [e.get("id")[8:] for e in ET.fromstring(drawing).findall(NS+"g")
            if e.get("id").startswith("balloon-")]
    missing, extra = sorted(rows.keys()-set(seen)), sorted(set(seen)-rows.keys())
    holds = [f"Clearance below {MARGIN} mm at {k}" for k in blocked]
    if missing or extra or len(seen) != len(set(seen)):
        holds.append("Review unresolved balloon coverage")
    report = dict(
        drawing="DS-002", revision="B", release=False, holds=holds,
        sha256=dict(svg=hashlib.sha256(original).hexdigest(), trace=hashlib.sha256(blob).hexdigest()),
        coverage=dict(expected=len(rows), balloons=len(seen), checks=len(checks),
                      missing=missing, extra=extra),
        clearance=dict(required_mm=MARGIN, minimum_mm=min(r["clearance_mm"] for r in items),
                       blocked=blocked), items=items,
    )
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    svg_out, table, review = [out / ("balloons." + ext) for ext in ("svg", "csv", "json")]
    for file in (svg_out, table, review):
        if file.exists() or file.is_symlink():
            raise FileExistsError(file)
    with table.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["balloon", "operation", "check", "surface", "title", "raw",
                         "unit", "datum", "method", "dxf_handles"])
        for r in items:
            for mark in r["checks"]:
                writer.writerow([r["id"], r["operation"], mark, checks[mark]["surface"],
                                 r["title"], r["raw"], r["unit"], r["datum"],
                                 r["method"], " ".join(r["handles"])])
    with svg_out.open("x", encoding="utf8", newline="\n") as stream:
        stream.write(drawing)
    with review.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    return report


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("svg", type=Path)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = generate(args.svg, args.trace, args.out)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps({k: report[k] for k in ("coverage", "clearance", "holds", "release")}))
    raise SystemExit(1 if report["holds"] else 0)
