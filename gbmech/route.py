"""Suggest workholding and process questions from a projection evidence record."""

from math import dist, hypot, isfinite


def _vector(values, n=3):
    if not isinstance(values, (list, tuple)) or len(values) != n:
        raise ValueError("Unexpected vector length")
    if not all(type(x) in (int, float) and isfinite(x) for x in values):
        raise ValueError("Expected finite numeric coordinates")
    return tuple(values)


def _size(box):
    size = tuple(b - a for a, b in zip(box, box[3:]))
    if min(size) <= 0 or not isfinite(hypot(*size)):
        raise ValueError("Invalid model bounds")
    return size


def _axis(face):
    axis = _vector(face["axis"])
    length = hypot(*axis)
    if not isfinite(length) or length < 1e-12:
        raise ValueError("Degenerate axis")
    return tuple(x / length for x in axis), _vector(face["origin"])


def _cross_norm(a, b):
    x, y, z = a
    i, j, k = b
    return hypot(y * k - z * j, z * i - x * k, x * j - y * i)


def _same_line(a, b, eps):
    # A reversed normal or an origin translated along an axis defines the same line.
    return (
        _cross_norm(a[0], b[0]) < 1e-8
        and _cross_norm(a[0], [x - y for x, y in zip(a[1], b[1])]) <= eps
    )


def _features(faces, eps):
    outer, inner, partial = [], [], 0
    for face in faces:
        line = _axis(face)
        diameter, span = _vector([face["diameter_mm"], face["angular_span_deg"]], 2)
        if (
            diameter <= 0
            or not 0 < span <= 360.00001
            or type(face["internal"]) is not bool
        ):
            raise ValueError("Invalid cylinder evidence")
        if span < 359.99999:
            partial += 1
        elif face["internal"]:
            if not any(_same_line(line, other, eps) for other in inner):
                inner.append(line)
        else:
            box = _vector(face["bounds_mm"], 6)
            _size(box)
            outer.append((line, box, diameter))
    return outer, inner, partial


def _encloses(outer, bounds, eps):
    """A little boss on a block cannot establish a turning envelope."""
    if not outer or not all(_same_line(outer[0][0], c[0], eps) for c in outer):
        return False
    # For a complete cylindrical band of height h, the box span in direction i
    # is h * |axis_i| + diameter * sqrt(1 - axis_i**2). Cropped faces can still
    # report 360 degrees in their parameter range, so verify the box as well.
    for (axis, origin), box, diameter in outer:
        center = [(a + b) / 2 for a, b in zip(box, box[3:])]
        if not _same_line((axis, origin), (axis, center), eps):
            return False
        projected = [
            span - diameter * hypot(*(a for j, a in enumerate(axis) if i != j))
            for i, span in enumerate(_size(box))
        ]
        height = hypot(*projected)
        if height <= eps or dist(projected, [height * abs(a) for a in axis]) > eps:
            return False
    for i in range(6):
        extreme = min if i < 3 else max
        edge = extreme(c[1][i] for c in outer)
        if abs(edge - bounds[i]) > eps:
            return False
    return True


def suggest(model: dict) -> dict:
    """Read a trusted projection.json object. Never infer design or release limits."""
    if model.get("units") != "mm" or model.get("solid_count") != 1:
        raise ValueError("Expected one millimetre solid")
    bounds = _vector(model["bounds_mm"], 6)
    size = _size(bounds)
    eps = max(1e-7, hypot(*size) * 1e-8)
    if dist(size, _vector(model["size_mm"])) > eps:
        raise ValueError("Inconsistent model envelope")
    outer, inner, partial = _features(model["cylinders"], eps)
    ordered = sorted(size)
    thin_axis = size.index(ordered[0])
    plate_like = (
        not outer
        and len(inner) >= 2
        and ordered[0] <= 0.4 * ordered[1]
        and all(
            hypot(*(x for i, x in enumerate(axis) if i != thin_axis)) < 1e-8
            for axis, _ in inner
        )
    )
    evidence = {
        "size_mm": list(size),
        "full_outer_faces": len(outer),
        "distinct_inner_axes": len(inner),
        "partial_faces": partial,
    }
    holds = [
        "核实材料、毛坯状态、热处理、产量及每道工序的可用余量。",
        "按受控图样确认基准、公差、粗糙度和检验方法。模型几何不能决定验收值。",
        "由工艺人员确认机床、工装、刀具可达性及试制结果后再作生产决策。",
    ]
    if partial:
        holds.append(
            "局部圆柱面可能来自槽端、倒圆或拆分面，逐项对照剖视图，不能按孔数统计。"
        )
    if _encloses(outer, bounds, eps):
        line = outer[0][0]
        offset = sum(not _same_line(line, axis, eps) for axis in inner)
        kind = "回转件带偏置孔" if offset else "回转轴套"
        evidence.update(
            axis=list(line[0]),
            offset_axes=offset,
            reason="整周外圆柱面同轴，合并包络覆盖六个方向的模型极值。",
        )
        steps = [
            "比较棒料、管料或成形毛坯，检查端面余量与夹持区。",
            "评估端面与外圆作为首装定位面，规划粗车和翻面找正。",
        ]
        if len(inner) > offset:
            steps.append("核实中心孔通盲与台阶，比较先孔后外圆和同装夹精加工方案。")
        steps.append("按功能轴线安排精加工，检查换装后的轴向尺寸链与径向找正。")
        if offset:
            steps.append("为偏置孔另建分度或铣钻工位，用不对称特征复核方位和孔口方向。")
        steps.append("松夹后分截面复测直径和轴向定位，按图样复核跳动及孔位要求。")
        holds.append(
            "包络不能证明整体旋转对称。先核实偏心、断续表面、回转干涉及支承条件。"
        )
    elif plate_like:
        kind = "板状多孔"
        evidence.update(
            short_axis="XYZ"[thin_axis],
            reason="短向包络明显较小，至少两条不同的整周内圆柱轴线平行于短向。",
        )
        steps = [
            "评估板坯厚度余量和夹紧变形，选择稳定支承并避开孔出口。",
            "比较分面粗加工与交替翻面方案，建立平面和侧向定位。",
            "统一孔系坐标，核实孔的入口侧与深度，再按精度需求比较钻、扩、铰或镗。",
            "安排外形及局部特征加工，松夹复测厚度、平面变化和孔间位置。",
        ]
        holds.append("同轴锪孔与通孔按一条轴线计。核实两侧对向盲孔、槽端及翻面镜像。")
    else:
        kind = "复杂或非回转"
        evidence.update(
            reason="现有包络和整周圆柱证据不足以确定单轴车削或薄板孔系路线。"
        )
        steps = [
            "从剖视图识别主支承面、薄壁、遮挡区域和可供夹紧的余料。",
            "按刀具接近方向分组特征，比较多次装夹、分度和专用工装方案。",
            "用独立见证点复核每次换装的基准转换，试制后复查变形。",
            "在不可达区域封闭前安排中间检验，终检按功能基准复核关联特征。",
        ]
        holds.append("倾斜模型、拆分圆柱面或非正交孔系需重新定向并人工分解加工特征。")
    return dict(
        route_type=kind, evidence=evidence, steps=steps, holds=holds, release=False
    )
