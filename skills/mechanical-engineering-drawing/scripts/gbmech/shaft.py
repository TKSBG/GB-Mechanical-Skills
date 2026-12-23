"""Measured, coaxial stepped shafts and sleeves with explicit dimension intent."""

from collections import deque
from decimal import Decimal
import hashlib
import json
from math import hypot, isclose, pi
from pathlib import Path
import re
from tempfile import TemporaryDirectory

FILES = ("drawing.dxf", "drawing.svg", "projection.json")
# Import precision in mm, independent of all product tolerance specifications.
EPS = 1e-6


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _unique(pairs):
    values = {}
    for key, value in pairs:
        _require(key not in values, "Duplicate intent key " + key)
        values[key] = value
    return values


def _dimension(value):
    _require(
        type(value) in (int, float)
        and abs(value) <= 100000
        and Decimal(str(value)).as_tuple().exponent >= -4,
        "Expected finite mm values of at most four decimal places",
    )
    return Decimal(str(value))


def _limits(row):
    nominal = _dimension(row.get("diameter", row.get("length")))
    return nominal + _dimension(row["lower"]), nominal + _dimension(row["upper"])


def _validate(spec):
    keys = {
        "schema",
        "axis",
        "units",
        "code",
        "name",
        "material",
        "outside",
        "bore",
        "axial",
        "notes",
    }
    _require(
        isinstance(spec, dict) and set(spec) == keys, "Invalid shaft intent fields"
    )
    _require(
        type(spec["schema"]) is int and spec["schema"] == 1 and spec["units"] == "mm",
        "Expected shaft intent version 1 in mm",
    )
    _require(
        spec["axis"] in ("+X", "-X", "+Y", "-Y", "+Z", "-Z"),
        "Supply a signed principal axis",
    )
    notes = spec["notes"]
    _require(isinstance(notes, list) and len(notes) <= 3, "Expected up to three notes")
    for text, limit in [
        (spec["name"], 9),
        (spec["code"], 20),
        (spec["material"], 10),
        *((line, 36) for line in notes),
    ]:
        _require(
            isinstance(text, str)
            and text.isprintable()
            and text.strip()
            and len(text) <= limit
            and "%%" not in text
            and "\\" not in text,
            "Check title block, materials and note lengths",
        )
    _require(
        re.fullmatch("[A-Za-z0-9 ./_-]+", spec["code"]), "Use an ASCII drawing code"
    )
    outside, bore, lengths = spec["outside"], spec["bore"], spec["axial"]
    _require(
        isinstance(outside, list) and 1 <= len(outside) <= 8, "Expected 1 to 8 steps"
    )
    count = len(outside)
    _require(
        isinstance(lengths, list) and len(lengths) == count,
        "One independent axial control per interval required",
    )
    ids = set()
    graph = [[] for _ in range(count + 1)]
    for is_axial, rows in [
        (False, outside + ([] if bore is None else [bore])),
        (True, lengths),
    ]:
        fields = {"id", "lower", "upper"} | (
            {"length", "from", "to"} if is_axial else {"diameter"}
        )
        for row in rows:
            _require(
                isinstance(row, dict) and set(row) == fields, "Invalid dimension fields"
            )
            code = row["id"]
            _require(
                isinstance(code, str)
                and re.fullmatch(r"[A-Z][A-Z0-9_]{0,13}", code)
                and code not in ids,
                "Invalid or duplicate dimension id",
            )
            ids.add(code)
            lo, hi = _limits(row)
            _require(
                0 < lo < hi and row["lower"] <= 0 <= row["upper"],
                "Expected positive size and increasing deviations containing zero",
            )
            if is_axial:
                a, b = row["from"], row["to"]
                _require(
                    type(a) is int
                    and type(b) is int
                    and 0 <= a <= count
                    and 0 <= b <= count
                    and a != b,
                    "Station indexes must be different vertices in 0..N",
                )
                graph[a].append((b, row))
                graph[b].append((a, row))
    if bore is not None:
        _require(
            all(_limits(row)[0] > _limits(bore)[1] for row in outside),
            "Wall can vanish at a diameter limit",
        )
    for a, b in zip(outside, outside[1:]):
        _require(
            _limits(a)[1] < _limits(b)[0] or _limits(b)[1] < _limits(a)[0],
            "Adjacent diameters can lose their shoulder at limit size",
        )
    # N edges connecting all N+1 stations form a tree, with no redundant loop.
    widths = []
    for i in range(count):
        pending = deque([(i, [], Decimal(0), Decimal(0))])
        seen = set()
        while pending:
            vertex, path, low, high = pending.popleft()
            if vertex in seen:
                continue
            seen.add(vertex)
            if vertex == i + 1:
                _require(
                    low > 0, "A shoulder or groove can vanish under the stated limits"
                )
                widths.append(
                    dict(
                        stations=[i, i + 1],
                        chain=path,
                        limits_mm=[float(low), float(high)],
                    )
                )
                break
            for target, row in graph[vertex]:
                if target not in seen:
                    lo, hi = _limits(row)
                    if target < vertex:
                        lo, hi = -hi, -lo
                    signed = ("+" if target > vertex else "-") + row["id"]
                    pending.append((target, path + [signed], low + lo, high + hi))
        else:
            raise ValueError("Disconnected stations or redundant axial loop")
    return widths


def _extract(path, spec):
    from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Plane
    from . import draw_geometry as geo

    solid, info = geo.read_model(path)
    bounds = info["bounds_mm"]
    axis = "XYZ".index(spec["axis"][1])
    positive = spec["axis"][0] == "+"
    center = [(a + b) / 2 for a, b in zip(bounds, bounds[3:])]
    span = info["size_mm"][axis]
    # The main view's paper-right vector points from station 0 to station N.
    right = [0, 0, 0]
    right[axis] = 1 if positive else -1
    normal = [0, -1, 0] if axis != 1 else [1, 0, 0]
    end_normal = [-a for a in right]
    for raw in geo.children(solid, geo.TopAbs_FACE):
        face = geo.BRepAdaptor_Surface(geo.TopoDS.Face_s(raw))
        if face.GetType() != GeomAbs_Cylinder:
            _require(
                face.GetType() == GeomAbs_Plane
                and abs(face.Plane().Axis().Direction().Coord()[axis]) > 1 - 1e-10,
                "Unexpected geometry: only coaxial cylinders and flat end faces supported",
            )
    exterior, interior = [], []
    for c in info["cylinders"]:
        _require(
            abs(c["angular_span_deg"] - 360) < EPS and abs(c["axis"][axis]) > 1 - 1e-10,
            "Expected complete cylindrical faces along the selected axis",
        )
        _require(
            all(abs(c["origin"][i] - center[i]) <= EPS for i in range(3) if i != axis),
            "Cylinders are not coaxial",
        )
        b = c["bounds_mm"]
        if positive:
            p, q = b[axis] - bounds[axis], b[axis + 3] - bounds[axis]
        else:
            p, q = bounds[axis + 3] - b[axis + 3], bounds[axis + 3] - b[axis]
        (interior if c["internal"] else exterior).append(
            (round(p, 8), round(q, 8), c["diameter_mm"])
        )
    exterior.sort()
    _require(len(exterior) == len(spec["outside"]), "Outer face count mismatch")
    stations = [0.0]
    for (a, b, d), control in zip(exterior, spec["outside"]):
        _require(abs(a - stations[-1]) <= EPS and b > a, "Noncontiguous shaft")
        _require(
            abs(d - control["diameter"]) <= EPS, "Diameter mismatch " + control["id"]
        )
        stations.append(b)
    _require(abs(stations[-1] - span) <= EPS, "Shaft does not span the full model")
    bore = spec["bore"]
    _require(len(interior) == int(bore is not None), "Through bore count mismatch")
    if bore is not None:
        p, q, d = interior[0]
        _require(
            max(abs(p), abs(q - span), abs(d - bore["diameter"])) <= EPS,
            "Bore size or axial limits disagree with intent",
        )
    bore_d = interior[0][2] if interior else 0.0
    expected_volume = (
        pi / 4 * sum((d * d - bore_d * bore_d) * (b - a) for a, b, d in exterior)
    )
    _require(
        isclose(expected_volume, info["volume_mm3"], rel_tol=1e-8, abs_tol=1e-7),
        "STEP volume differs from the reconstructed cylinder stack",
    )
    for row in spec["axial"]:
        measured = abs(stations[row["to"]] - stations[row["from"]])
        _require(
            abs(measured - row["length"]) <= EPS, "Station length mismatch " + row["id"]
        )

    depth = 2 * hypot(*info["size_mm"]) + 1 if bore else None
    main = geo.project(solid, center, normal, right, depth)
    left = geo.project(solid, center, end_normal, normal)
    # Compare each labelled cylinder to both flanks in the real HLR result.
    edges = [edge["points"] for edge in main["visible"] if edge["type"] == "line"]
    for a, b, d in exterior + interior:
        for y in (-d / 2, d / 2):
            check = [a - span / 2, y, b - span / 2, y]
            _require(
                any(
                    all(abs(x - v) <= EPS for x, v in zip((*p, *q), check))
                    for p, q in edges
                ),
                "Expected projected flank missing",
            )
    _require(
        all(e["type"] == "circle" for e in left["visible"]),
        "Unexpected end view boundaries",
    )
    info["views"] = {"section" if bore else "front": main, "left": left}
    info["verified_stations_mm"] = [list(row) for row in exterior]
    info["bore_mm"] = bore_d
    return info


def generate(step: Path, intent: Path, output: Path) -> dict:
    """Generate a checked drawing proposal, rejecting mismatched geometry or intent."""
    step, intent, output = map(Path, (step, intent, output))
    _require(
        step.suffix.lower() in {".stp", ".step"} and step.is_file(), "Choose STEP input"
    )
    if any((output / name).exists() or (output / name).is_symlink() for name in FILES):
        raise FileExistsError("Choose a fresh output folder")
    raw = intent.read_bytes()
    spec = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique)
    spans = _validate(spec)
    content = step.read_bytes()
    with TemporaryDirectory() as folder:
        scratch = Path(folder)
        model = scratch / "input.step"
        model.write_bytes(content)
        try:
            import ezdxf
            from .shaft_sheet import plot

            data = _extract(model, spec)
        except ImportError as exc:
            raise RuntimeError(
                "Install the drawing dependencies to process STEP"
            ) from exc
        data.update(
            source_sha256=hashlib.sha256(content).hexdigest(),
            intent_sha256=hashlib.sha256(raw).hexdigest(),
            release=False,
            example=False,
            axis=spec["axis"],
            sheet_mm=[420, 297],
            files=list(FILES),
            projection="first-angle",
            width_checks=spans,
        )
        sheet = plot(data, spec)
        sheet.save(scratch / "drawing.dxf", scratch / "drawing.svg")
        doc = ezdxf.readfile(scratch / "drawing.dxf")
        audit = doc.audit()
        _require(not audit.has_errors and not audit.has_fixes, "DXF audit failed")
        data["annotation_handles"] = sheet.annotations
        data["dimension_count"] = len(doc.modelspace().query("DIMENSION"))
        _require(
            data["dimension_count"] == len(data["requirements"]),
            "Unexpected number of dimension entities",
        )
        for key, handles in sheet.annotations.items():
            dim = doc.entitydb[handles[0]]
            req = data["requirements"][key]
            _require(
                len(handles) == 1
                and dim.dxftype() == "DIMENSION"
                and dim.get_xdata("GBMECH")[0].value == key,
                "DXF control link mismatch",
            )
            measurement = dim.get_measurement() * dim.override()["dimlfac"]
            _require(
                abs(measurement - req["nominal"]) <= EPS, "DXF scale or value mismatch"
            )
            actual = [
                e.dxf.text for e in dim.virtual_entities() if e.dxftype() == "TEXT"
            ]
            _require(actual == req["display"], "DXF dimension presentation mismatch")
        (scratch / "projection.json").write_text(
            json.dumps(data, allow_nan=False, ensure_ascii=False, indent=2) + "\n",
            encoding="utf8",
            newline="\n",
        )
        output.mkdir(parents=True, exist_ok=True)
        for filename in FILES:
            with (output / filename).open("xb") as target:
                target.write((scratch / filename).read_bytes())
    return data
