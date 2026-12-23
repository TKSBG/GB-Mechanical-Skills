"""Offline dimensional and geometrical checks. Millimetres, degrees. No production sign-off."""

from itertools import product, combinations
from math import cos, sin, radians, hypot, dist, sqrt, fsum, isfinite


def _need(ok, why):
    if not ok:
        raise ValueError(why)


def _obj(d, keys, required=""):
    _need(type(d) is dict, "Expected object")
    _need(
        set(d) <= set(keys.split()),
        "Unknown field(s): " + str(set(d) - set(keys.split())),
    )
    _need(
        set(required.split()) <= set(d),
        "Missing field(s): " + str(set(required.split()) - set(d)),
    )


def _arr(v, n=1, m=128):
    _need(type(v) is list and n <= len(v) <= m, f"Expected array length {n}..{m}")
    return v


def _name(v):
    _need(type(v) is str and v.strip() == v and 1 <= len(v) <= 80, "Invalid identifier")
    return v


def _names(v, n=0, m=3):
    a = [_name(x) for x in _arr(v, n, m)]
    _need(len(a) == len(set(a)), "Duplicate identifier")
    return a


def _num(v, low=-1e6, high=1e6):
    _need(
        type(v) in (int, float) and low <= v <= high and isfinite(v),
        f"Expected finite number {low}..{high}",
    )
    return float(v)


def _pos(v):
    return _num(v, 1e-8)


def _vec(v, n=3):
    return [_num(x) for x in _arr(v, n, n)]


def _limits(v):
    lo, hi = _vec(v, 2)
    _need(_pos(lo) <= hi, "Reversed limits")
    return lo, hi


def _r(v):
    return round(v, 10)


def _result(errors, review, scope, **extra):
    return dict(
        units="mm",
        status="conflict" if errors else "review" if review else "candidate",
        release=False,
        errors=errors,
        review=review,
        scope=scope,
        **extra,
    )


def _band(item):
    a, b = _limits(item)
    _need(0 < a <= b, "Supply positive diameter limits")
    return "custom", a, b


def fit_selector(data: dict) -> dict:
    """Screen hole/shaft band pairs. nominal, holes and shafts as arrays of explicit [lo,hi] limits. Optional diametral_min/max or position, radial_error, min_net, max_loose in mm."""
    _obj(
        data,
        "nominal holes shafts position radial_error min_net max_loose diametral_min diametral_max",
        "nominal",
    )
    base = _pos(data["nominal"])
    holes = [_band(a) for a in _arr(data.get("holes"), 1, 16)]
    shafts = [_band(a) for a in _arr(data.get("shafts"), 1, 16)]
    tp, other = (_num(data.get(k, 0), 0) for k in ["position", "radial_error"])
    net, loose = (
        _num(data[k], 0) if k in data else None for k in ["min_net", "max_loose"]
    )
    diam_min, diam_max = (
        _num(data[k]) if k in data else None for k in ["diametral_min", "diametral_max"]
    )
    _need(net is None or loose is None or net <= loose, "min_net > max_loose")
    _need(
        diam_min is None or diam_max is None or diam_min <= diam_max,
        "diametral_min > diametral_max",
    )
    review = []
    if net is None and diam_min is None:
        review.append("缺少最紧条件，未筛选最小间隙或最大过盈。")
    if loose is None and diam_max is None:
        review.append("缺少最松条件，未筛选最大间隙或最小过盈。")
    if net is not None and not {"position", "radial_error"} <= set(data):
        review.append("未填位置度直径或其他径向预算，缺项按零试算。")
    rows = []
    for h, s in product(holes, shafts):
        low, high = _r(h[1] - s[2]), _r(h[2] - s[1])
        g = _r((low - tp) / 2 - other)
        reasons = []
        if net is not None and g < net:
            reasons.append("min_net")
        if loose is not None and high / 2 > loose:
            reasons.append("max_loose")
        if diam_min is not None and low < diam_min:
            reasons.append("diametral_min")
        if diam_max is not None and high > diam_max:
            reasons.append("diametral_max")
        rows.append(
            dict(
                hole=h[0],
                shaft=s[0],
                hole_limits=h[1:],
                shaft_limits=s[1:],
                fit=(
                    "clearance"
                    if low >= 0
                    else "interference" if high <= 0 else "transition"
                ),
                diametral_limits=[low, high],
                min_net=g,
                max_loose=_r(high / 2),
                position_diameter_budget=(
                    None if net is None else _r(low - 2 * (net + other))
                ),
                combined_width=_r(high - low),
                violations=reasons,
            )
        )
    feasible = sorted(
        [i for i, r in enumerate(rows) if not r["violations"]],
        key=lambda i: -rows[i]["combined_width"],
    )
    return _result(
        [] if feasible else ["所有候选均违反至少一个给定约束。"],
        review,
        "仅比较给定孔轴极限尺寸，nominal 仅供记录，未核对基本尺寸或配合代号。"
        "理想同轴尺寸极限，直径差带符号。位置度只从最小单边净隙扣半径。"
        "候选按两项公差宽度之和降序，未评估成本、包络及压力。",
        inputs=dict(
            nominal=base,
            position=tp,
            radial_error=other,
            min_net=net,
            max_loose=loose,
            diametral_min=diam_min,
            diametral_max=diam_max,
            assumed_zero=sorted({"position", "radial_error"} - set(data)),
        ),
        candidates=rows,
        feasible_indices=feasible,
        reference="Limits supplied by the caller in mm",
    )


def _cross(a, b):
    x, y, z = a
    u, v, w = b
    return [y * w - z * v, z * u - x * w, x * v - y * u]


def _sub(a, b):
    return [x - y for x, y in zip(a, b)]


def _dot(a, b):
    return fsum(x * y for x, y in zip(a, b))


def _unit(a):
    m = hypot(*a)
    _need(m > 1.0e-12, "Degenerate vector")
    return [x / m for x in a]


def _rank(rows):
    # Independent rows of the point contact Jacobian [n, r × n].
    basis = []
    for row in rows:
        a = _unit(row)
        for _ in range(2):
            for b in basis:
                d = _dot(a, b)
                a = [x - d * y for x, y in zip(a, b)]
        if hypot(*a) > 1.0e-9:
            basis.append(_unit(a))
    return len(basis)


def datum_designer(data: dict) -> dict:
    """Design and verify a planar locating sequence. contacts=[{id,role:support|guide|stop,normal:[x,y,z],points:[[x,y,z]],confirmed:bool}], optional order,required_rank."""
    _obj(data, "contacts order required_rank", "contacts")
    reasons = []
    errors = []
    rows = {}
    roles = {}
    for c in _arr(data["contacts"], 1, 12):
        _obj(c, "id role normal points confirmed", "id role normal")
        key = _name(c["id"])
        _need(key not in rows, "Repeated datum")
        role = _name(c["role"])
        _need(role in ("support", "guide", "stop"), "Unknown role")
        roles[key] = ("support", "guide", "stop").index(role)
        n = _unit(_vec(c["normal"]))
        _need(type(c.get("confirmed", False)) is bool, "confirmed must be bool")
        if not c.get("confirmed"):
            reasons.append(key + " 的实际定位功能待核。")
        if "points" in c:
            pts = [_vec(p) for p in _arr(c["points"], 1, 64)]
            heights = [_dot(n, p) for p in pts]
            _need(
                max(heights) - min(heights) < 1e-6,
                "Contact points must lie on one nominal plane",
            )
            rows[key] = [n + _cross(p, n) for p in pts]
        else:
            reasons.append(key + " 未给接触点，按整块理想平面估算。")
            rows[key] = [n + [0] * 3] + [
                [0] * 3 + _cross(a, n)
                for a in ((1, 0, 0), (0, 1, 0), (0, 0, 1))
                if hypot(*_cross(a, n)) > 1e-8
            ]
    order = _names(data.get("order", sorted(roles, key=roles.get)), 1, 12)
    _need(set(order) == set(rows), "order must list all contacts exactly once")
    needed = data.get("required_rank", 6)
    _need(type(needed) is int and 1 <= needed <= 6, "required_rank must be 1..6")
    seq = []
    jac = []
    r = 0
    for key in order:
        jac.extend(rows[key])
        new = _rank(jac)
        seq.append(dict(id=key, added=new - r, rank=new, remaining=6 - new))
        if new == r:
            reasons.append(key + " 未限制新的自由度。")
        r = new
    if r < needed:
        errors.append("定位秩小于要求，存在未限制的运动。")
    if len(jac) > r:
        reasons.append("存在相关约束，复核接触冗余、浮动或变形。")
    if len(order) > 3:
        reasons.append("多点夹具需先定义如何形成基准，不能直接串列为基准框格。")
    return _result(
        errors,
        reasons,
        "按支承、导向、止挡顺序建议。无摩擦小位移刚体，假定接触维持。秩不说明单侧接触稳定或基准可复现。",
        sequence=seq,
        rank=r,
        free_dof=6 - r,
    )


def _flatness(points):
    # Minimum slab of a finite 3-D point set. A supporting face or two
    # opposing nonparallel edges provide a candidate normal. Small clouds only.
    edges = [_sub(p, q) for p, q in combinations(points, 2)]
    width = None
    for a, b in combinations(edges, 2):
        n = _cross(a, b)
        if hypot(*n) <= 1e-12:
            continue
        n = _unit(n)
        z = [_dot(n, p) for p in points]
        span = max(z) - min(z)
        if width is None or span < width:
            width = span
    _need(width is not None, "Collinear flatness sample")
    return _r(width)


_GD = {
    "locate_axis": ("position", "圆柱，直径值"),
    "seat": ("parallelism", "平行于基准的两平面"),
    "support": ("flatness", "自由两平行平面"),
    "common_seat": ("parallelism", "共用一对平行于基准的平面"),
}


def gdt_designer(data: dict) -> dict:
    """Screen datum-aligned samples. See assets/advanced/gdt_designer.json for an axis example."""
    _obj(data, "controls", "controls")
    out = []
    errors = []
    review = []
    seen = set()
    for c in _arr(data["controls"], 1, 32):
        _obj(
            c,
            "id function kind datums expected_datums tolerance axis_errors surfaces points height_limit diameter common",
            "id function",
        )
        h = _name(c["id"])
        _need(h not in seen, "Duplicate control")
        seen.add(h)
        func = _name(c["function"])
        _need(func in _GD, "Unsupported function")
        kind, zone = _GD[func]
        ds = _names(c.get("datums", []))
        allowed = {
            "position": {"axis_errors", "diameter"},
            "parallelism": {"surfaces", "height_limit", "common"},
            "flatness": {"points"},
        }[kind]
        _need(
            (
                set(c)
                & {
                    "axis_errors",
                    "surfaces",
                    "points",
                    "height_limit",
                    "diameter",
                    "common",
                }
            )
            <= allowed,
            "Field incompatible with function",
        )
        tol = _pos(c["tolerance"]) if "tolerance" in c else None
        rec = dict(id=h, suggested_kind=kind, zone=zone, datums=ds, tolerance=tol)
        out.append(rec)
        if tol is None:
            review.append(h + " 缺少功能限值。")
        if "kind" not in c:
            review.append(h + " 尚未核对图面公差种类。")
        elif _name(c["kind"]) != kind:
            errors.append(h + " 现有公差种类与功能候选不符。")
        if "expected_datums" in c:
            if ds != _names(c["expected_datums"]):
                errors.append(h + " 基准名称或顺序不符。")
        elif kind != "flatness":
            review.append(h + " 基准顺序尚无独立对照。")
        value = None
        if kind == "position":
            if not ds:
                errors.append(h + " 固定孔位须提供定位基准。")
            elif len(ds) < 3:
                review.append(h + " 复查定位基准约束的自由度。")
            if "diameter" in c:
                _need(type(c["diameter"]) is bool, "diameter must be bool")
                if not c["diameter"]:
                    errors.append(h + " 孔轴圆柱公差带缺直径符号。")
            else:
                review.append(h + " 需核图面直径符号。")
            if "axis_errors" in c:
                vals = []
                for samples in _arr(c["axis_errors"], 1, 64):
                    a = [_vec(p) for p in _arr(samples, 1, 256)]
                    if len({p[2] for p in a}) < 2:
                        review.append(h + " 轴向采样不足以反映倾斜。")
                    vals.append(_r(2 * max(hypot(p[0], p[1]) for p in a)))
                rec["axis_diameters"] = vals
                value = max(vals)
        elif kind == "parallelism":
            if not ds:
                errors.append(h + " 面平行度缺少基准。")
            common = func == "common_seat"
            if "common" in c:
                _need(type(c["common"]) is bool, "common must be bool")
                if c["common"] != common:
                    errors.append(h + " 独立或共用带与功能要求不一致。")
            else:
                review.append(h + " 单独或共用带标注形式待核。")
            if "height_limit" in c:
                limit = _num(c["height_limit"], 0)
            if "surfaces" in c:
                surfaces = [
                    [_num(z) for z in _arr(v, 1, 512)]
                    for v in _arr(c["surfaces"], 1, 64)
                ]
                if any(len(v) < 3 for v in surfaces):
                    review.append(h + " 每面需补足非共线测点。")
                if common or "height_limit" in c:
                    _need(len(surfaces) > 1, "Need at least two surfaces")
                spans = [_r(max(v) - min(v)) for v in surfaces]
                means = [fsum(v) / len(v) for v in surfaces]
                joint = _r(max(map(max, surfaces)) - min(map(min, surfaces)))
                spread = _r(max(means) - min(means))
                rec.update(individual=spans, combined=joint, mean_height_spread=spread)
                if "height_limit" in c and spread > limit:
                    errors.append(h + " 各面采样均值极差超限。")
                value = joint if common else max(spans)
        else:
            if ds:
                errors.append(h + " 平面度不能附带基准。")
            if "points" in c:
                pts = [_vec(p) for p in _arr(c["points"], 3, 16)]
                a = list(dict.fromkeys(map(tuple, pts)))
                _need(len(a) >= 3, "Flatness requires three distinct sample points")
                if len(a) < len(pts):
                    review.append(h + " 重复测点已去重，须核查采样覆盖范围。")
                if len(a) == 3:
                    review.append(h + " 三点确定平面，须增加测点。")
                value = _flatness(a)
        rec["sample_zone_width"] = value
        if value is None:
            review.append(h + " 无实测点，仅建议公差带。")
        elif tol is not None:
            rec["margin"] = _r(tol - value)
            if value > tol:
                errors.append(h + " 样点所需公差带超过给定限值。")
    return _result(
        errors,
        review,
        "离散点几何筛查。未自动拟合基准、提取轴线或补偿材料要求。请另核采样范围、形状和测量不确定度。",
        controls=out,
    )


def _circle_candidates(a, b):
    x, y, r = a
    u, v, s = b
    d = hypot(x - u, y - v)
    if d < 1e-12 or d > r + s + 1e-10 or d < abs(r - s) - 1.0e-10:
        return
    k = (d * d + (r - s) * (r + s)) / (2 * d)
    h = sqrt(max(0.0, r * r - k * k))
    for t in [h, -h]:
        yield x + (k * (u - x) - t * (v - y)) / d, y + (k * (v - y) + t * (u - x)) / d


def _section(g, xy, extra, rad, ax):
    # Each station defines a disk in translation space. A shoulder and
    # adjacent straight slot boundaries add a radius and/or an X strip.
    rb, rs = _pos(g["hole"]) / 2, _pos(g["rod"]) / 2
    budget = rb - rs - rad
    bounds = None
    endpoints = []
    if any(x in g for x in ("fillet", "depth", "projection", "chamfer")):
        _need(
            {"fillet", "depth", "projection", "chamfer"} <= set(g),
            "Incomplete blind bore section",
        )
        h, r = _pos(g["depth"]), _num(g["fillet"], 0)
        z, c = _pos(g["projection"]), _num(g["chamfer"], 0)
        _need(c < min(rs, z) and r < min(h, rb), "Invalid chamfer or bore fillet")
        for radius, extension in ((rs - c, z), (rs, z - c)):
            # Along a straight chamfer the gap to the fillet is concave,
            # so the two endpoints bound the whole segment.
            endpoints.append((radius, extension))
            y = extension + ax - (h - r)
            if y > r + 1e-10:
                budget = -1.0
            elif y > 0:
                budget = min(budget, rb - r + sqrt(max(0.0, r * r - y * y)) - radius)
    else:
        _need(ax == 0, "min_axial needs a bore section")
    if any(x in g for x in ("mouth", "inner", "outer", "half_width")):
        _need(
            {"mouth", "inner", "outer", "half_width"} <= set(g),
            "Incomplete shoulder section",
        )
        m = _num(g["mouth"], 0)
        _need(
            _pos(g["outer"]) > _pos(g["inner"]) >= rs and _pos(g["half_width"]) > 0,
            "Invalid shoulder",
        )
        if endpoints:
            _need(m < h - r, "Mouth chamfer meets floor radius")
        budget = min(budget, g["inner"] - rb - m)
        bounds = g["half_width"] - g["outer"] - extra

    def check(p):
        x, y = p
        e = dist(p, xy["bore_xy"]) + extra
        lateral = _r(rb - rs - e)
        margin = _r(lateral - rad)
        rec = dict(id=xy["id"], offset=_r(e), radial=lateral)
        if endpoints:
            gaps = []
            for rr, zz in endpoints:
                a = max(0.0, rr + e - rb + r)
                if a > r + 1.0e-10:
                    gaps.append(None)
                else:
                    gaps.append(_r(h - r + sqrt(max(0.0, r * r - a * a)) - zz))
            rec.update(chamfer_gaps=gaps, axial=None if None in gaps else min(gaps))
            if rec["axial"] is not None:
                margin = min(margin, _r(rec["axial"] - ax))
        if bounds is not None:
            rec["slot_margin"] = _r(bounds - abs(x - xy["seat_xy"][0]))
            rec["mouth_margin"] = _r(g["inner"] - rb - m - e)
            margin = min(margin, rec["slot_margin"], rec["mouth_margin"])
        rec["margin"] = margin
        return rec

    return budget - extra, bounds, check, bool(endpoints), bounds is not None


def assembly_variation(data: dict) -> dict:
    """Check a parallel-axis rod group in common poses [x,y,yaw_deg]. geometry={hole,rod,...}, stations=[{id,bore_xy,rod_xy,...}], optional free_xy translation search. All lengths mm."""
    keys = "hole rod depth fillet projection chamfer mouth inner outer half_width"
    _obj(
        data,
        "geometry stations poses free_xy min_radial min_axial radial_error",
        "geometry stations",
    )
    _obj(data["geometry"], keys, "hole rod")
    extra, rad, ax = (
        _num(data.get(k, 0), 0) for k in ("radial_error", "min_radial", "min_axial")
    )
    poses = [_vec(v) for v in _arr(data.get("poses", [[0, 0, 0]]), 1, 32)]
    free = data.get("free_xy", False)
    _need(type(free) is bool, "free_xy must be bool")
    ss = []
    errors = []
    review = []
    ids = set()
    results = []
    for s in _arr(data["stations"], 1, 32):
        _obj(s, "id bore_xy rod_xy seat_xy geometry", "id bore_xy rod_xy")
        n = _name(s["id"])
        _need(n not in ids, "Repeated station id")
        ids.add(n)
        _obj(s.get("geometry", {}), keys)
        g = {**data["geometry"], **s.get("geometry", {})}
        x, y = _vec(s["rod_xy"], 2)
        a, b = _vec(s["bore_xy"], 2)
        u, _ = _vec(s.get("seat_xy", [a, b]), 2)
        budget, w, check, bottom, shoulder = _section(
            g, dict(id=n, bore_xy=[a, b], seat_xy=[u, b]), extra, rad, ax
        )
        if not bottom:
            review.append(n + " 未检查孔底。")
        if not shoulder:
            review.append(n + " 未检查环肩。")
        elif "seat_xy" not in s:
            review.append(n + " 暂把孔心作为两槽中点。")
        ss.append((x, y, a, b, u, budget, w, check))
    if free:
        review.append("平移搜索不限制行程。须确认装配允许的浮动和实际基准约束。")
    if "radial_error" not in data:
        review.append("未另扣模型外径向误差。")
    if not rad or (
        not ax
        and any(
            "depth" in {**data["geometry"], **s.get("geometry", {})}
            for s in data["stations"]
        )
    ):
        review.append("几何接触边界不保证工作净隙。")
    for tx, ty, deg in poses:
        co, si = cos(radians(deg)), sin(radians(deg))
        disks = []
        evaluate = []
        lo = -float("inf")
        hi = float("inf")
        for x, y, a, b, u, budget, w, check in ss:
            X, Y = co * x - si * y, si * x + co * y
            disks.append((a - X, b - Y, budget))
            if w is not None:
                lo, hi = max(lo, u - X - w), min(hi, u - X + w)
            evaluate.append((X, Y, check))

        def candidate_xy():
            # If the closed intersection is nonempty it contains a disk
            # centre or a boundary intersection, including the strip edges.
            yield tx, ty
            for x, y, r in disks:
                yield x, y
                for bound in (lo, hi):
                    if abs(bound - x) <= r + 1.0e-10:
                        dy = sqrt(max(0.0, r * r - (bound - x) ** 2))
                        yield bound, y + dy
                        yield bound, y - dy
            for a, b in combinations(disks, 2):
                yield from _circle_candidates(a, b)

        def evaluate_at(i, j):
            details = [f((x + i, y + j)) for x, y, f in evaluate]
            return dict(
                pose=[_r(i), _r(j), deg],
                min_margin=min(v["margin"] for v in details),
                stations=details,
            )

        rec = evaluate_at(tx, ty)
        rec["given_pose"] = rec["pose"]
        if (
            free
            and rec["min_margin"] < 0
            and lo <= hi + 1.0e-10
            and min(r for _, _, r in disks) >= -1.0e-10
        ):
            for i, j in candidate_xy():
                if not lo - 1.0e-10 <= i <= hi + 1.0e-10 or not all(
                    hypot(x - i, y - j) <= r + 1.0e-10 for x, y, r in disks
                ):
                    continue
                other = evaluate_at(i, j)
                if other["min_margin"] >= 0:
                    other["given_pose"] = rec["given_pose"]
                    rec = other
                    break
        results.append(rec)
    feasible = [i for i, r in enumerate(results) if r["min_margin"] >= 0]
    if not feasible:
        errors.append("指定姿态条件下未找到所有工位同时满足要求的解。")
    elif len(feasible) < len(results):
        review.append("只有部分姿态满足约束，复核实际允许的姿态范围。")
    if any(r["min_margin"] == 0 for r in results):
        review.append("存在刚好用完预算的姿态。")
    return _result(
        errors,
        review,
        "给定直径与平行轴，孔杆共用 XY 刚体位姿。只试所列转角。直线倒角按 45°。槽沿 Y 贯通。未解倾斜、变形、摩擦和接触力。",
        poses=results,
        feasible_indices=feasible,
    )
