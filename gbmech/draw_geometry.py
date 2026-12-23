"""Open CASCADE geometry extraction. Coordinates are in millimetres."""

from math import degrees, hypot, isclose, isfinite, tau

from OCP.Bnd import Bnd_Box
from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Section
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.BRepLib import BRepLib
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.GeomAbs import GeomAbs_Circle, GeomAbs_Cylinder, GeomAbs_Line
from OCP.GProp import GProp_GProps
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID, TopAbs_EDGE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.gp import gp_Ax2, gp_Dir, gp_Pln, gp_Pnt


def children(obj, kind):
    iterator = TopExp_Explorer(obj, kind)
    while iterator.More():
        yield iterator.Current()
        iterator.Next()


def bounds(obj):
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(obj, box, False, False)
    return [round(v, 8) for v in box.Get()]


def read_model(step):
    reader = STEPControl_Reader()
    if (
        reader.ReadFile(str(step.resolve())) != IFSelect_RetDone
        or reader.TransferRoots() < 1
    ):
        raise ValueError("Cannot transfer STEP geometry")
    solids = list(children(reader.OneShape(), TopAbs_SOLID))
    if len(solids) != 1 or not BRepCheck_Analyzer(solids[0]).IsValid():
        raise ValueError("Expected one valid solid")
    solid = solids[0]
    limits = bounds(solid)
    size = [round(b - a, 8) for a, b in zip(limits, limits[3:])]
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(solid, props)
    if min(size) <= 0 or not all(map(isfinite, size)) or props.Mass() <= 0:
        raise ValueError("Invalid volume or bounds")
    cylinders = []
    for face in children(solid, TopAbs_FACE):
        surface = BRepAdaptor_Surface(TopoDS.Face_s(face))
        if surface.GetType() != GeomAbs_Cylinder:
            continue
        cyl = surface.Cylinder()
        cylinders.append(
            dict(
                axis=list(cyl.Axis().Direction().Coord()),
                origin=list(cyl.Location().Coord()),
                diameter_mm=round(2 * cyl.Radius(), 8),
                bounds_mm=bounds(face),
                angular_span_deg=round(
                    degrees(surface.LastUParameter() - surface.FirstUParameter()), 8
                ),
                internal=face.Orientation() == TopAbs_REVERSED,
            )
        )
    return solid, dict(
        units="mm",
        solid_count=1,
        bounds_mm=limits,
        size_mm=size,
        volume_mm3=round(props.Mass(), 8),
        cylinders=cylinders,
    )


def curves(shape, mapping):
    if shape.IsNull():
        return
    BRepLib.BuildCurves3d_s(shape)
    for edge in children(shape, TopAbs_EDGE):
        curve = BRepAdaptor_Curve(TopoDS.Edge_s(edge))
        start, stop = curve.FirstParameter(), curve.LastParameter()
        kind = curve.GetType()
        if kind == GeomAbs_Circle and isclose(stop - start, tau, abs_tol=1e-7):
            circle = curve.Circle()
            yield dict(
                type="circle",
                center=mapping(circle.Location().Coord()),
                radius=round(circle.Radius(), 8),
            )
            continue
        count = 1 if kind == GeomAbs_Line else 96
        pts = [
            mapping(curve.Value(start + (stop - start) * i / count).Coord())
            for i in range(count + 1)
        ]
        xs, ys = zip(*pts)
        if hypot(max(xs) - min(xs), max(ys) - min(ys)) < 1e-7:
            continue
        # Orthographic projection can collapse a circular edge to a line.
        if max(xs) - min(xs) < 1e-7:
            pts = [[xs[0], min(ys)], [xs[0], max(ys)]]
        elif max(ys) - min(ys) < 1e-7:
            pts = [[min(xs), ys[0]], [max(xs), ys[0]]]
        yield dict(type="line" if len(pts) == 2 else "polyline", points=pts)


def merge(edges):
    """Merge only collinear axis-aligned fragments. Preserve sampled curves."""
    spans = {}
    rest = []
    for edge in edges:
        if edge["type"] == "line":
            a, b = edge["points"]
            if a[0] == b[0] or a[1] == b[1]:
                fixed = int(a[1] == b[1])
                spans.setdefault((fixed, a[fixed]), []).append(
                    sorted([a[1 - fixed], b[1 - fixed]])
                )
                continue
        if edge not in rest:
            rest.append(edge)
    for (fixed, value), intervals in sorted(spans.items()):
        merged = []
        for lo, hi in sorted(intervals):
            if merged and lo <= merged[-1][1] + 1e-7:
                merged[-1][1] = max(hi, merged[-1][1])
            else:
                merged.append([lo, hi])
        for span in merged:
            pts = [[v, value] if fixed else [value, v] for v in span]
            rest.append(dict(type="line", points=pts))
    return rest


def project(solid, origin, normal, right, depth=None):
    """An optional depth selects a plane through origin and keeps the far half."""
    axis = gp_Ax2(gp_Pnt(*origin), gp_Dir(*normal), gp_Dir(*right))
    up = list(axis.YDirection().Coord())
    info = dict(origin=origin, toward_observer=normal, right=right, up=up)
    if depth is not None:

        def local(point):
            return [
                round(sum((x - y) * v for x, y, v in zip(point, origin, d)), 7)
                for d in (right, up)
            ]

        cut = BRepAlgoAPI_Section(
            solid, gp_Pln(gp_Pnt(*origin), gp_Dir(*normal)), False
        )
        cut.Build()
        if not cut.IsDone():
            raise ValueError("Section operation failed")
        info["section"] = merge(curves(cut.Shape(), local))
        if not info["section"]:
            raise ValueError("The centre plane misses the solid")
        corner = [
            o - depth * (n + x + y) for o, n, x, y in zip(origin, normal, right, up)
        ]
        clip = BRepPrimAPI_MakeBox(
            gp_Ax2(gp_Pnt(*corner), gp_Dir(*normal), gp_Dir(*right)),
            2 * depth,
            2 * depth,
            depth,
        )
        clipped = BRepAlgoAPI_Common(solid, clip.Shape())
        if (
            not clipped.IsDone()
            or clipped.Shape().IsNull()
            or not list(children(clipped.Shape(), TopAbs_SOLID))
        ):
            raise ValueError("No retained solid behind the cut")
        solid = clipped.Shape()
        if not BRepCheck_Analyzer(solid).IsValid():
            raise ValueError("Invalid retained solid")
    hlr = HLRBRep_Algo()
    hlr.Add(solid)
    hlr.Projector(HLRAlgo_Projector(axis))
    hlr.Update()
    hlr.Hide()
    result = HLRBRep_HLRToShape(hlr)
    for suffix, name in (("V", "visible"), ("H", "hidden")):

        def xy(p):
            return [round(p[0], 7), round(p[1], 7)]

        info[name] = merge(
            curve
            for prefix in ("", "OutLine")
            for curve in curves(getattr(result, prefix + suffix + "Compound")(), xy)
        )
    if not info["visible"]:
        raise ValueError("No visible contours")
    return info


def extract(step, example):
    solid, info = read_model(step)
    b = info["bounds_mm"]
    center = [(x + y) / 2 for x, y in zip(b, b[3:])]
    depth = 2 * hypot(*info["size_mm"]) + 1
    if example:
        views = dict(
            section=project(solid, center, [1, 0, 0], [0, 0, -1], depth),
            left=project(solid, center, [0, 0, 1], [1, 0, 0]),
        )
    else:
        views = dict(
            front=project(solid, center, [0, -1, 0], [1, 0, 0]),
            left=project(solid, center, [-1, 0, 0], [0, -1, 0]),
            top=project(solid, center, [0, 0, 1], [1, 0, 0]),
            section=project(solid, center, [0, -1, 0], [1, 0, 0], depth),
        )
    info["views"] = views
    return info
