"""One A3 scene, emitted as an editable DXF and as a portable SVG plot."""

from contextlib import contextmanager
from html import escape
from math import ceil, cos, dist, floor, hypot, log10, sin, sqrt, tau

import ezdxf
from ezdxf.enums import TextEntityAlignment


PENS = {
    "VISIBLE": 0.5,
    "HIDDEN": 0.18,
    "AXIS": 0.18,
    "CUT": 0.6,
    "SECTION": 0.18,
    "DIM": 0.25,
    "SYMBOL": 0.25,
    "NOTES": 0.25,
    "FRAME": 0.5,
}
DASH = {"AXIS": [12, 2, 2, 2], "HIDDEN": [4, 2]}


def point(p):
    return f"{p[0]:.5f},{297-p[1]:.5f}"


class Sheet:
    def __init__(self):
        self.doc = ezdxf.new("R2013", units=4)
        self.doc.header["$MEASUREMENT"] = 1
        self.doc.header["$LIMMAX"] = (420, 297)
        self.doc.set_modelspace_vport(310, center=(210, 148.5))
        self.doc.styles.add("GB-Text", font="simsun.ttc")
        self.doc.dimstyles.new(
            "GB-Review",
            dxfattribs={"dimtxt": 3.5, "dimasz": 3.0, "dimdec": 2, "dimtad": 1},
        )
        for layer, width in PENS.items():
            attrs = {"lineweight": int(round(width * 100))}
            if layer in DASH:
                dash = DASH[layer]
                pattern = [sum(dash)] + [d * (-1) ** i for i, d in enumerate(dash)]
                self.doc.linetypes.add(layer + "-LT", pattern=pattern)
                attrs["linetype"] = layer + "-LT"
            self.doc.layers.add(layer, dxfattribs=attrs)
        self.target = self.doc.modelspace()
        self.annotations = {}
        self.doc.appids.new("GBMECH")
        self.svg = [
            '<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297">',
            "<title>GB Mechanical Skills / STEP projection / 教学草图，禁止加工</title>",
            '<style>@page{size:A3 landscape;margin:0}text{font-family:Arial,SimSun,"Noto Sans CJK SC",sans-serif;fill:#111}</style>',
            '<rect width="420" height="297" fill="white"/>',
        ]

    @contextmanager
    def mark(self, identifier):
        """Bind each design control to its editable entities and SVG fragment."""
        if identifier in self.annotations:
            raise ValueError("Duplicate control ID")
        start = len(self.target)
        self.svg.append(f'<g id="{identifier}"><title>{identifier}</title>')
        yield
        self.svg.append("</g>")
        entities = list(self.target)[start:]
        for entity in entities:
            entity.set_xdata("GBMECH", [(1000, identifier)])
        self.annotations[identifier] = [e.dxf.handle for e in entities]

    def save(self, dxf, svg):
        self.doc.saveas(dxf)
        svg.write_text("\n".join(self.svg + ["</svg>", ""]), encoding="utf-8")

    @staticmethod
    def style(layer):
        dash = ""
        if layer in DASH:
            dash = ' stroke-dasharray="' + " ".join(map(str, DASH[layer])) + '"'
        return f'fill="none" stroke="#111" stroke-width="{PENS[layer]}"{dash}'

    def path(self, layer, *points):
        if len(points) == 2:
            self.target.add_line(*points, dxfattribs={"layer": layer})
        else:
            self.target.add_lwpolyline(points, dxfattribs={"layer": layer})
        self.svg.append(
            f'<polyline points="{" ".join(map(point,points))}" {self.style(layer)}/>'
        )

    def circle(self, layer, center, radius):
        self.target.add_circle(center, radius, dxfattribs={"layer": layer})
        self.svg.append(
            f'<circle cx="{center[0]}" cy="{297-center[1]}" r="{radius}" {self.style(layer)}/>'
        )

    def box(self, layer, x, y, w, h):
        self.path(layer, (x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y))

    def arrow(self, layer, tip, tail, length=3.2, width=0.9):
        dx, dy = (t - p for p, t in zip(tip, tail))
        d = hypot(dx, dy)
        u, v = dx / d, dy / d
        points = [tip] + [
            (
                tip[0] + length * u - i * width * v / 2,
                tip[1] + length * v + i * width * u / 2,
            )
            for i in [-1, 1]
        ]
        self.target.add_solid(points, dxfattribs={"layer": layer})
        self.svg.append(
            f'<polygon points="{" ".join(map(point,points))}" fill="#111"/>'
        )

    def text(self, x, y, value, h=3.5, layer="NOTES", vertical=False, start=False):
        angle = 90 if vertical else 0
        dxf_align = (
            TextEntityAlignment.MIDDLE_LEFT
            if start
            else TextEntityAlignment.MIDDLE_CENTER
        )
        attr = {"layer": layer, "style": "GB-Text", "width": 0.84}
        self.target.add_text(
            value, height=h, rotation=angle, dxfattribs=attr
        ).set_placement((x, y), align=dxf_align)
        anchor = "start" if start else "middle"
        self.svg.append(
            f'<text transform="translate({x} {297-y}) rotate({-angle}) scale(0.84 1)" '
            f'font-size="{1.22*h}" text-anchor="{anchor}" dominant-baseline="central">{escape(value)}</text>'
        )

    @contextmanager
    def dimension(self, a, b, base, label, text_center, vertical=False):
        """Keep the measured endpoints and a custom presentation block in the DXF."""
        model = self.doc.modelspace()
        dim = model.add_linear_dim(
            base=base,
            p1=a,
            p2=b,
            text=label,
            angle=90 if vertical else 0,
            dimstyle="GB-Review",
            dxfattribs={"layer": "DIM"},
        )
        geometry = self.doc.blocks.new_anonymous_block("D")
        dim.dimension.dxf.geometry = geometry.name
        dim.dimension.dxf.text_midpoint = text_center
        self.target = geometry
        try:
            yield
        finally:
            self.target = model

    def view(self, view, at, scale, show_hidden=False, hatch=False):
        view.update(sheet_center_mm=list(at), scale=scale)

        def xy(pair):
            return tuple(o + scale * v for o, v in zip(at, pair))

        if show_hidden:
            # Centre marks for round, face-on edges. Coaxial rims share one mark.
            radii = {}
            for edge in view["visible"]:
                if edge["type"] == "circle":
                    center = xy(edge["center"])
                    radii[center] = max(edge["radius"] * scale, radii.get(center, 0))
            for (x, y), radius in radii.items():
                r = radius + min(2.5, radius / 2)
                self.path("AXIS", (x - r, y), (x + r, y))
                self.path("AXIS", (x, y - r), (x, y + r))
        if hatch:
            for a, b in hatch_lines(view["section"], 4 / scale):
                self.path("SECTION", xy(a), xy(b))
        for name in ["hidden", "visible"] if show_hidden else ["visible"]:
            layer = name.upper()
            for edge in view[name]:
                if name == "hidden" and edge in view["visible"]:
                    continue
                if edge["type"] == "circle":
                    self.circle(layer, xy(edge["center"]), scale * edge["radius"])
                else:
                    self.path(layer, *map(xy, edge["points"]))


def hatch_lines(edges, pitch):
    """Clip 45-degree hatch strokes by odd/even crossings of the cut loops."""
    segments = []
    for edge in edges:
        if edge["type"] == "circle":
            x, y = edge["center"]
            r = edge["radius"]
            pts = [
                (x + r * cos(tau * i / 180), y + r * sin(tau * i / 180))
                for i in range(181)
            ]
        else:
            pts = edge["points"]
        segments.extend(zip(pts, pts[1:]))
    intercepts = [y - x for line in segments for x, y in line]
    for i in range(floor(min(intercepts) / pitch), ceil(max(intercepts) / pitch) + 1):
        intercept = (i + 0.371) * pitch
        hits = []
        for (x, y), (u, v) in segments:
            p, q = y - x, v - u
            if min(p, q) <= intercept < max(p, q):
                t = (intercept - p) / (q - p)
                hits.append((x + t * (u - x), y + t * (v - y)))
        if len(hits) % 2:
            raise ValueError("Open section contour, inspect the cut before hatching")
        hits.sort()
        for a, b in zip(hits[::2], hits[1::2]):
            if dist(a, b) > 1e-6:
                yield a, b


def frame(s, name, code, ratio, material):
    s.box("FRAME", 25, 5, 390, 287)
    for a, b in [
        ((210, 287), (210, 297)),
        ((210, 0), (210, 10)),
        ((0, 148.5), (30, 148.5)),
        ((410, 148.5), (420, 148.5)),
    ]:
        s.path("FRAME", a, b)
    s.box("FRAME", 235, 5, 180, 45)
    for x in (290, 340):
        s.path("FRAME", (x, 5), (x, 50))
    for y in (20, 35):
        s.path("NOTES", (235, y), (415, y))
    s.path("NOTES", (315, 5), (315, 20))
    for x, y, label in [
        (262.5, 42.5, "GB Mechanical Skills"),
        (262.5, 27.5, "第一角画法    单位 mm"),
        (262.5, 12.5, "教学草图   禁止加工"),
        (315, 42.5, "材料 / MATERIAL"),
        (315, 27.5, material),
        (302.5, 12.5, "A3"),
        (327.5, 12.5, ratio),
    ]:
        s.text(x, y, label, h=3.4)
    s.text(377.5, 42.5, "STEP   /   投影复核", h=3.8)
    s.text(377.5, 27.5, name, h=5.2)
    s.text(377.5, 12.5, code, h=4.7)


def generic_sheet(model):
    s = Sheet()
    x, y, z = model["size_mm"]
    target = min(158 / max(x, y), 82 / max(z, y))
    exponent = floor(log10(target))
    scale = max(
        base * 10**exponent
        for base in (1, 2, 2.5, 5)
        if base * 10**exponent <= target * (1 + 1e-10)
    )
    ratio = f"{scale:g}:1" if scale >= 1 else f"1:{1/scale:g}"
    frame(s, "单实体投影", "REVIEW", ratio, "待核实")
    for key, at, title in (
        ("front", (125, 226), "主视图"),
        ("left", (319, 226), "左视图"),
        ("top", (125, 111), "俯视图"),
        ("section", (319, 111), "B–B"),
    ):
        s.view(
            model["views"][key],
            at,
            scale,
            show_hidden=key != "section",
            hatch=key == "section",
        )
        s.text(at[0], at[1] + 50, title, h=4.2)
    for side in (-1, 1):
        xmark = 125 + side * (x * scale / 2 + 7)
        s.path("CUT", (xmark - 5, 111), (xmark + 5, 111))
        s.path("CUT", (xmark, 102), (xmark, 111))
        s.arrow("CUT", (xmark, 111), (xmark, 102), length=4, width=1.5)
        s.text(xmark, 97, "B", 4.2)
    s.path("AXIS", (123 - x * scale / 2, 111), (127 + x * scale / 2, 111))
    s.text(33, 43, "投影范围", 4.3, start=True)
    s.text(
        33,
        31,
        "按模型坐标轴正投影，B–B 通过包围盒中心。尺寸、基准与加工要求待定。",
        start=True,
    )
    s.text(
        33,
        20,
        "虚线表示遮挡边。曲线可能经离散处理。模型与视向需由设计者确认。",
        start=True,
    )
    return s
