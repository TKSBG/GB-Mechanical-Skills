"""Explicit teaching intent for the DS-002 spindle, revision B, in millimetres."""

from math import isclose, pi, sqrt

from .draw_sheet import Sheet, frame


def verify(model):
    # Convert each cylindrical face to stations increasing from the left end.
    expected = [
        (0, 40, 48),
        (40, 86, 64),
        (86, 110, 86),
        (110, 164, 60),
        (164, 171, 44),
        (171, 206, 50),
    ]
    external = []
    internal = []
    for surface in model["cylinders"]:
        bounds = surface["bounds_mm"]
        row = (206 - bounds[5], 206 - bounds[2], surface["diameter_mm"])
        (internal if surface["internal"] else external).append(row)
    if sorted(external) != expected or internal != [(0, 206, 24)]:
        raise ValueError("Spindle diameters or stations disagree with revision B")
    volume = pi / 4 * sum((d * d - 24**2) * (b - a) for a, b, d in expected)
    if not isclose(model["volume_mm3"], volume, rel_tol=1e-8):
        raise ValueError("Spindle volume mismatch")
    full = model["views"]["left"]["visible"]
    if len(full) != 4 or sorted(c.get("radius", 0) for c in full) != [12, 24, 32, 43]:
        raise ValueError("Unexpected visible radii")
    cut = model["views"]["section"]
    if len(cut["section"]) != 28 or len(cut["visible"]) != 26:
        raise ValueError("Unexpected section topology")
    axial = {
        tuple(p for pt in e["points"] for p in pt)
        for e in cut["visible"]
        if e["type"] == "line"
    }
    for start, end, diameter in expected + internal:
        for y in (diameter / 2, -diameter / 2):
            if (start - 103, y, end - 103, y) not in axial:
                raise ValueError("Projected flank missing")
    model["verified_stations_mm"] = [list(row) for row in expected]


def horizontal(s, a, b, y, tol, small=False):
    x1, y1 = a
    x2, y2 = b
    tx = (x1 + x2) / 2 if not small else x2 + 12
    label = f"{x2-x1}±{tol}"
    with s.dimension(a, b, (x1, y), f"<>±{tol}", (tx, y + 3.4)):
        s.path("DIM", (x1, y1 + 2), (x1, y + 2))
        s.path("DIM", (x2, y2 + 2), (x2, y + 2))
        if small:
            s.path("DIM", (x1 - 6, y), (x2 + 23, y))
            s.arrow("DIM", (x1, y), (x1 - 6, y))
            s.arrow("DIM", (x2, y), (x2 + 6, y))
        else:
            s.path("DIM", (x1, y), (x2, y))
            s.arrow("DIM", (x1, y), (x2, y))
            s.arrow("DIM", (x2, y), (x1, y))
        s.text(tx, y + 3.4, label, layer="DIM")


def diameter(s, ref, d, x, upper="", lower=""):
    hi, lo = 155 + d / 2, 155 - d / 2
    sign = 1 if x > ref else -1
    label = "Ø<>" + (f" {upper}/{lower}" if upper else "")
    with s.dimension(
        (ref, lo), (ref, hi), (x, lo), label, (x - 3.3, 155), vertical=True
    ):
        for h in (lo, hi):
            s.path("DIM", (ref + sign * 2, h), (x + sign * 2, h))
        s.path("DIM", (x, lo), (x, hi))
        s.arrow("DIM", (x, lo), (x, hi))
        s.arrow("DIM", (x, hi), (x, lo))
        s.text(x - 3.5, 150 if upper else 155, f"Ø{d}", 3.5, "DIM", vertical=True)
        if upper:
            s.text(x - 5.4, 160, upper, 2.6, "DIM", vertical=True)
            s.text(x - 1.9, 160, lower, 2.6, "DIM", vertical=True)


def leader(s, d, ref, tip, bend, tx, ty):
    a, b = (ref, 155 - d / 2), (ref, 155 + d / 2)
    with s.dimension(a, b, bend, "Ø<>", (tx, ty), vertical=True):
        s.path("DIM", tip, bend, (tx + 6, bend[1]))
        s.arrow("DIM", tip, bend)
        s.text(tx, ty, f"Ø{d}", 3.5, "DIM")


def finish(s, x, y, ra):
    # The surface symbol and the adjacent text remain separate CAD primitives.
    s.path("SYMBOL", (x - 2.9, y + 5), (x, y), (x + 6.4, y + 11), (x + 20, y + 11))
    s.path("SYMBOL", (x - 2.9, y + 5), (x + 2.9, y + 5))
    s.text(x + 13.5, y + 8.2, "Ra " + ra, 3.3, "SYMBOL")


def runout(s, tip, x, y):
    bend = (tip[0], y)
    s.path("SYMBOL", tip, bend, (x, y))
    s.arrow("SYMBOL", tip, bend)
    s.box("SYMBOL", x, y - 4, 26, 8)
    for u in (x + 8, x + 18):
        s.path("SYMBOL", (u, y - 4), (u, y + 4))
    a, b = (x + 2.3, y - 2.8), (x + 5.7, y + 2.8)
    s.path("SYMBOL", a, b)
    s.arrow("SYMBOL", b, a, length=2.7, width=1.2)
    s.text(x + 13, y, "0.02", 3.1, "SYMBOL")
    s.text(x + 22, y, "A", 3.4, "SYMBOL")


def cylindricity(s):
    s.path("SYMBOL", (134, 143), (134, 149), (146, 149))
    s.arrow("SYMBOL", (134, 143), (134, 149))
    s.box("SYMBOL", 146, 145, 18, 8)
    s.path("SYMBOL", (154, 145), (154, 153))
    s.circle("SYMBOL", (150, 149), 2)
    for offset in (-2.15, 2.15):
        s.path("SYMBOL", (149 + offset, 146.2), (151 + offset, 151.8))
    s.text(159, 149, "0.01", 3.1, "SYMBOL")
    s.path("SYMBOL", (55, 143), (55, 115))
    s.arrow("SYMBOL", (55, 139), (55, 143), length=4, width=4.2)
    s.box("SYMBOL", 51, 107, 8, 8)
    s.text(55, 111, "A", 3.5, "SYMBOL")


def spindle_sheet(model):
    verify(model)
    s = Sheet()
    frame(s, "空心阶梯轴", "DS-002   /   B", "1:1", "45 钢")
    s.view(model["views"]["section"], (172, 155), 1, hatch=True)
    s.view(model["views"]["left"], (340, 155), 1)
    s.path("AXIS", (64, 155), (279, 155))
    s.path("AXIS", (293, 155), (387, 155))
    s.path("AXIS", (340, 108), (340, 202))
    s.text(172, 273, "B–B", 5)
    for sign in (-1, 1):
        top = 155 + sign * 53
        s.path("CUT", (340, top - 8 * sign), (340, top), (329, top))
        s.arrow("CUT", (329, top), (340, top), 5.2, 1.8)
        s.text(340, top + 6 * sign, "B", 4.3)
    for key, a, b, y in [
        ("C02", (69, 179), (109, 187), 212),
        ("C03", (69, 179), (155, 198), 232),
        ("C04", (155, 198), (179, 198), 212),
        ("C05", (240, 180), (275, 180), 232),
    ]:
        with s.mark(key):
            horizontal(s, a, b, y, "0.05")
    with s.mark("C06"):
        horizontal(s, (233, 185), (240, 180), 209, "0.05", small=True)
    with s.mark("C01"):
        horizontal(s, (69, 179), (275, 180), 256, "0.10")
    with s.mark("D01"):
        diameter(s, 69, 48, 39, "0", "−0.02")
    with s.mark("C07"):
        diameter(s, 69, 24, 55, "+0.02", "0")
    with s.mark("D06"):
        diameter(s, 275, 50, 289, "0", "−0.02")
    with s.mark("D03"):
        diameter(s, 340, 86, 400)
    with s.mark("D04"):
        leader(s, 60, 188, (188, 125), (195, 96), 201, 99)
    with s.mark("D05"):
        leader(s, 44, 236.5, (236.5, 133), (237, 112), 243, 115)
    with s.mark("D02"):
        leader(s, 64, 340, (324, 155 + 16 * sqrt(3)), (302, 219), 308, 222)
    with s.mark("C08"):
        cylindricity(s)
    with s.mark("C09"):
        runout(s, (83, 131), 99, 101)
    with s.mark("C10"):
        runout(s, (261, 130), 274, 94)
    with s.mark("C12"):
        finish(s, 81, 179, "1.6")
    with s.mark("C13"):
        finish(s, 247, 180, "1.6")
    with s.mark("C11"):
        finish(s, 183, 143, "1.6")
    with s.mark("C14"):
        finish(s, 364, 54, "3.2")
        s.text(389, 59, "(", 6)
        s.path("SYMBOL", (391, 60), (394, 55), (400, 65.4))
        s.text(403, 59, ")", 6)
    s.text(33, 65, "技术要求", 4.8, start=True)
    notes = [
        "1    未注线性尺寸公差 ±0.10，未注角度公差 ±0.5°。",
        "2    基准 A 取自直孔轴线。两端轴颈分别检查径向圆跳动。",
        "3    以右端面定位环槽右壁，复查槽宽及槽底直径。",
        "4    去毛刺，禁止擅加倒角。清洗并防锈。Ra 的单位为 μm。",
    ]
    for i, note in enumerate(notes):
        s.text(33, 53 - i * 11, note, 3.6, start=True)
    s.text(235, 61, "检验时避开孔口过渡区", 3.4, start=True)
    return s
