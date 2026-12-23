"""Fit controlled axial dimensions above the profile and diameter leaders below."""

from contextlib import contextmanager
from math import floor, log10

from .draw_sheet import Sheet, frame


def _fmt(value):
    return f"{value:.4f}".rstrip("0").rstrip(".")


def _strings(row):
    """Return template, main display and optional upper/lower deviations."""
    prefix = "Ø" if "diameter" in row else ""
    value = prefix + _fmt(row.get("diameter", row.get("length")))
    hi, lo = row["upper"], row["lower"]
    if hi == -lo:
        suffix = "±" + _fmt(hi)
        return prefix + "<>" + suffix, [value + suffix]
    top = ("+" if hi else "") + _fmt(hi)
    bottom = _fmt(lo)
    return prefix + "<> " + top + "/" + bottom, [value, top, bottom]


def _width(row):
    words = _strings(row)[1]
    return (
        2.35 * len(words[0])
        + 2
        + (2.0 * max(map(len, words[1:])) + 2 if len(words) == 3 else 0)
    )


def _caption(s, row, cx, cy, vertical=False):
    words = _strings(row)[1]
    if len(words) == 1:
        s.text(cx, cy, words[0], 3.5, "DIM", vertical=vertical)
        return
    origin = -_width(row) / 2 + 1
    split = origin + len(words[0]) * 2.35 + 1
    for (x, y), value, height in zip(
        ((origin, 0), (split, 1.9), (split, -1.9)), words, (3.5, 2.7, 2.7)
    ):
        pos = (cx - y, cy + x) if vertical else (cx + x, cy + y)
        s.text(*pos, value, height, "DIM", vertical=vertical, start=True)


@contextmanager
def _measure(s, meta, row, a, b, base, label_at, vertical=False):
    template, display = _strings(row)
    name = row["id"]
    meta["requirements"][name] = dict(
        nominal=row.get("diameter", row.get("length")),
        template=template,
        display=display,
        points=[list(a), list(b)],
        lower=row["lower"],
        upper=row["upper"],
        scale=meta["scale"],
        control=row,
    )
    with s.mark(name):
        with s.dimension(a, b, base, template, label_at, vertical=vertical):
            yield
        dim = list(s.target)[-1]
        override = dim.override()
        override["dimlfac"] = 1.0 / meta["scale"]
        override["dimdec"] = 4
        override.commit()


def _axial(s, meta, rows, xs, top, y0):
    # Short spans first. A lane is shared only if the arrow and text envelopes fit.
    lanes = []

    def ends(row):
        return sorted((row["from"], row["to"]))

    for row in sorted(rows, key=lambda r: r["length"]):
        i, j = ends(row)
        a, b = xs[i], xs[j]
        w = _width(row)
        options = []
        if b - a >= w + 6:
            options.append((a, b, (a + b) / 2, False))
        options.extend(
            [
                (a - 6, b + 9 + w, b + 6 + w / 2, True),
                (a - 9 - w, b + 6, a - 6 - w / 2, True),
            ]
        )
        placed = False
        for level in range(len(lanes) + 1):
            height = y0 + 13 * level
            if height > 264:
                break
            used = lanes[level] if level < len(lanes) else []
            for low, high, tx, small in options:
                if low < 34 or high > xs[-1] + 27:
                    continue
                if any(l + 0.01 < high and r - 0.01 > low for l, r in used):
                    continue
                # An extension line from a future, outer tier must not cross this label.
                if any(abs(x - tx) < w / 2 + 1.5 for x in xs):
                    continue
                if level == len(lanes):
                    lanes.append([])
                used.append((low, high))
                lanes[level] = used
                placed = True
                break
            if placed:
                break
        if not placed:
            raise ValueError("No clear annotation space on A3 for " + row["id"])
        text = (tx, height + (4.5 if len(_strings(row)[1]) == 3 else 3.4))
        with _measure(s, meta, row, (a, top[i]), (b, top[j]), (a, height), text):
            for station in (i, j):
                x = xs[station]
                s.path("DIM", (x, top[station] + 1.8), (x, height + 1.8))
            s.path("DIM", (low, height), (high, height))
            s.arrow("DIM", (a, height), (a - 5 if small else b, height))
            s.arrow("DIM", (b, height), (b + 5 if small else a, height))
            _caption(s, row, *text)
    return len(lanes)


def _bore(s, meta, row, x0, y, radius):
    """Use a vertical diameter at the entry face, outside the hatched material."""
    a, b = y - radius, y + radius
    x = x0 - 18
    small = 2 * radius < _width(row) + 7
    end = b + _width(row) + 10 if small else b
    text = (x - 4.6, (b + _width(row) / 2 + 6) if small else y)
    with _measure(s, meta, row, (x0, a), (x0, b), (x, a), text, True):
        for h in (a, b):
            s.path("DIM", (x0 - 2, h), (x - 2, h))
        s.path("DIM", (x, a - 6 if small else a), (x, end))
        s.arrow("DIM", (x, a), (x, a - 6 if small else b))
        s.arrow("DIM", (x, b), (x, b + 6 if small else a))
        _caption(s, row, *text, vertical=True)


def _outer(s, meta, rows, xs, radii, y):
    """Separate the leader landing areas and keep stems clear of shoulders."""
    width = [max(22, _width(r) + 5) for r in rows]
    gap = 6
    left = max(32.0, xs[0] - 38)
    right = xs[-1] + 36
    total = sum(width) + (len(rows) - 1) * gap
    if total > right - left:
        raise ValueError("Diameter leaders need more paper width")
    # Reserve room for all later labels when centring each around its own segment.
    base = y - max(radii) - 37
    for i, (row, w, radius) in enumerate(zip(rows, width, radii)):
        x = (xs[i] + xs[i + 1]) / 2
        target = x - w / 2
        start = max(left, min(right - total, target))
        end = start + w
        left = end + gap
        total -= w + gap
        center = (start + w / 2, base + 4.7)
        # A short vertical stem exits even a recessed groove before fanning out.
        tip = (x, y - radius)
        tail = (x, y - max(radii) - 5)
        corner = (start, base) if x < start + w / 2 else (end, base)
        other = (end, base) if corner[0] == start else (start, base)
        with _measure(s, meta, row, tip, (x, y + radius), corner, center, True):
            s.path("DIM", tip, tail, corner, other)
            s.arrow(
                "DIM", tip, tail, length=3, width=min(0.95, (xs[i + 1] - xs[i]) / 3)
            )
            _caption(s, row, *center)


def plot(meta, spec):
    stations = meta["verified_stations_mm"]
    length = stations[-1][1]
    diameter = max(r[2] for r in stations)
    cap = min(300 / (length + diameter), 102 / diameter)
    order = 10 ** floor(log10(cap))
    scale = max(x * order for x in (1, 2, 2.5, 4, 5) if x * order <= cap * (1 + 1e-10))
    ratio = f"{scale:g}:1" if scale >= 1 else f"1:{1/scale:g}"
    meta.update(scale=scale, requirements={}, scale_label=ratio)
    s = Sheet()
    frame(s, spec["name"], spec["code"], ratio, spec["material"])
    y = 161.0
    x0 = 224 - (scale * (length + diameter) + 46) / 2
    x1 = x0 + scale * length
    xs = [x0] + [x0 + scale * row[1] for row in stations]
    radii = [row[2] * scale / 2 for row in stations]
    high = max(radii)
    if min(b - a for a, b in zip(xs, xs[1:])) < 1.8 or min(radii) < 3:
        raise ValueError("Section too small at the selected scale. Add a detail view.")
    if any(abs(a - b) < 0.85 for a, b in zip(radii, radii[1:])):
        raise ValueError("Shoulder too shallow. Add a detail view.")
    bore = meta["bore_mm"] * scale / 2
    if bore and (bore < 2 or min(radii) - bore < 1.5):
        raise ValueError("Bore or wall too small at the selected scale")
    hole = bool(bore)
    main = meta["views"]["section" if hole else "front"]
    s.view(main, ((x0 + x1) / 2, y), scale, hatch=hole)
    s.path("AXIS", (x0 - 4, y), (x1 + 4, y))
    ex = x1 + 46 + high
    s.view(meta["views"]["left"], (ex, y), scale)
    s.path("AXIS", (ex - high - 4, y), (ex + high + 4, y))
    s.path("AXIS", (ex, y - high - 4), (ex, y + high + 4))
    if hole:
        for sign in (-1, 1):
            h = y + sign * (high + 13)
            s.path("CUT", (ex, h - sign * 8), (ex, h), (ex - 12, h))
            s.arrow("CUT", (ex - 12, h), (ex, h), 5, 1.8)
            s.text(ex, h + sign * 6, "A", 4.2)
        _bore(s, meta, spec["bore"], x0, y, bore)
    top = [y + max(radii[max(0, i - 1) : i + 1]) for i in range(len(xs))]
    levels = _axial(s, meta, spec["axial"], xs, top, y + high + 14)
    if hole:
        s.text((x0 + x1) / 2, y + high + 14 + levels * 13 + 2, "A–A", 5)
    _outer(s, meta, spec["outside"], xs, radii, y)
    s.text(34, 51, "技术要求", 4.6, start=True)
    notes = [*spec["notes"], "图样供方案复核，技术条件与检测方法须经审签。"]
    for i, line in enumerate(notes, 1):
        s.text(34, 50 - i * 9.2, f"{i}    {line}", 3.5, start=True)
    return s
