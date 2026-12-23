"""Plot the trusted A3 SVG dialect of gbmech.draw_sheet and gbmech.balloons.

All geometry remains in paper millimetres. No browser, network or CAD session.
Unsupported drawing elements fail explicitly instead of disappearing in print.
"""

import os
import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from io import BytesIO
from itertools import groupby
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.ttfonts import TTFont, TTFError
from reportlab.pdfgen.canvas import Canvas


@lru_cache(maxsize=1)
def _fonts():
    # Use embedded subsets when available. Do not bundle or copy font files.
    win = Path(os.getenv("WINDIR") or "/nonexistent") / "Fonts"
    fonts = []
    for name, path in [
        ("GBPlotSong", win / "simsun.ttc"),
        ("GBPlotSC", win / "msyh.ttc"),
        ("GBPlotWQY", Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")),
        ("GBPlotSymbols", win / "seguisym.ttf"),
        ("GBPlotDejaVu", Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")),
    ]:
        if name == "GBPlotSC" and fonts:
            continue
        if path.is_file():
            try:
                face = TTFont(name, str(path))
            except TTFError:
                continue
            pdfmetrics.registerFont(face)
            fonts.append(face)
    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    return fonts


def _font(ch):
    # Keep Latin dimension text in the Arial-compatible Helvetica metrics.
    if ord(ch) <= 255 or ch in "–—…":
        return "Helvetica"
    for face in _fonts():
        if ord(ch) in face.face.charWidths:
            return face.fontName
    if ch in "−μΦφ⊥":
        return "Helvetica"  # ReportLab selects the standard Symbol face.
    return "STSong-Light"


def _color(value):
    if value == "white":
        value = "#fff"
    if re.fullmatch("#[0-9a-fA-F]{3}", value):
        value = "#" + "".join(c * 2 for c in value[1:])
    if not re.fullmatch("#[0-9a-fA-F]{6}", value):
        raise ValueError(f"Unsupported plot color {value!r}")
    return HexColor(value)


def _numbers(value):
    return [float(n) for n in value.replace(",", " ").split()]


def _transform(canvas, value):
    while value.strip():
        match = re.match(r"\s*(translate|rotate|scale)\(([^()]*)\)\s*", value)
        if not match:
            raise ValueError("Unexpected drawing transform")
        op, args = match[1], _numbers(match[2])
        if op == "rotate":
            canvas.rotate(*args)
        elif op == "translate":
            canvas.translate(*args)
        else:
            canvas.scale(*args)
        value = value[match.end() :]


def _text(canvas, el):
    value = " ".join((el.text or "").split())  # SVG default whitespace
    if re.search(
        r"(?i)file:/{1,3}|[a-z]:[\\/]|\\\\|/(?:Users|home|tmp|mnt|private)/", value
    ):
        raise ValueError("Remove local file paths from the drawing labels")
    size = float(el.attrib["font-size"])
    runs = [(name, "".join(chars)) for name, chars in groupby(value, _font)]
    widths = [pdfmetrics.stringWidth(text, name, size) for name, text in runs]
    x = float(el.get("x", 0))
    y = float(el.get("y", 0))
    x -= {"start": 0, "middle": 0.5, "end": 1}[el.get("text-anchor", "start")] * sum(
        widths
    )
    if el.get("dominant-baseline") == "central":
        y += 0.345 * size
    # The page uses SVG's downward y axis, but font outlines point up.
    canvas.scale(1, -1)
    canvas.setFillColor(_color(el.get("fill", "#111")))
    for (name, text), width in zip(runs, widths):
        if text.strip():  # Preserve whitespace advance without a blank PDF text object.
            canvas.setFont(name, size)
            canvas.drawString(x, -y, text)
        x += width


def _draw(canvas, el):
    name = el.tag.rsplit("}", 1)[-1]
    if name in ("title", "style"):
        return
    canvas.saveState()
    _transform(canvas, el.get("transform", ""))
    if name == "g":
        for child in el:
            _draw(canvas, child)
    elif name == "text":
        _text(canvas, el)
    else:
        stroke, fill = el.get("stroke", "none"), el.get("fill", "#000")
        if stroke != "none":
            canvas.setStrokeColor(_color(stroke))
            canvas.setLineWidth(float(el.get("stroke-width", 1)))
            if "stroke-dasharray" in el.attrib:
                canvas.setDash(_numbers(el.attrib["stroke-dasharray"]))
        if fill != "none":
            canvas.setFillColor(_color(fill))
        paint = dict(stroke=int(stroke != "none"), fill=int(fill != "none"))
        if name == "rect":
            canvas.rect(
                float(el.get("x", 0)),
                float(el.get("y", 0)),
                float(el.attrib["width"]),
                float(el.attrib["height"]),
                **paint,
            )
        elif name == "circle":
            canvas.circle(
                float(el.attrib["cx"]),
                float(el.attrib["cy"]),
                float(el.attrib["r"]),
                **paint,
            )
        elif name in ("polygon", "polyline"):
            coords = _numbers(el.attrib["points"])
            if len(coords) < 4 or len(coords) % 2:
                raise ValueError("Invalid plot polyline")
            path = canvas.beginPath()
            path.moveTo(*coords[:2])
            for i in range(2, len(coords), 2):
                path.lineTo(coords[i], coords[i + 1])
            if name == "polygon":
                path.close()
            canvas.drawPath(path, **paint)
        else:
            raise ValueError(f"Unsupported drawing element {name}")
    canvas.restoreState()


def render(svg: Path, pdf: Path) -> Path:
    """Write one landscape A3 sheet without incorporating local path metadata."""
    svg, pdf = Path(svg), Path(pdf)
    if svg.resolve() == pdf.resolve():
        raise ValueError("PDF output must differ from SVG input")
    root = ET.parse(svg).getroot()
    if root.tag.rsplit("}", 1)[-1] != "svg" or _numbers(root.get("viewBox", "")) != [
        0,
        0,
        420,
        297,
    ]:
        raise ValueError("Expected an A3 drawing with viewBox='0 0 420 297'")
    stream = BytesIO()
    page = Canvas(stream, pagesize=(420 * mm, 297 * mm), pageCompression=1, invariant=1)
    page.setTitle("GB Mechanical Skills / A3")
    page.setAuthor("GB Mechanical Skills")
    page.translate(0, 297 * mm)
    page.scale(mm, -mm)
    for el in root:
        _draw(page, el)
    page.showPage()
    page.save()
    pdf.parent.mkdir(parents=True, exist_ok=True)
    pdf.write_bytes(stream.getvalue())
    return pdf
