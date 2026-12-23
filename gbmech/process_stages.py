"""Schematic turning states. Abbreviate stock explicitly and never infer cutting paths."""

from html import escape as e

STATES = ("blank", "rough", "bore", "turn", "groove", "inspect")


def _check(ctx, config):
    ops, axis = ctx["plan"]["operations"], ctx["plan"]["axis"]
    seq = config["sequence"]
    if not axis or [s[0] for s in seq] != [o["id"] for o in ops] or tuple(s[1] for s in seq) != STATES:
        raise ValueError("Expected the six labelled turning states in process order")
    if not all(
        len(s) == 5
        and all(isinstance(t, str) and t.strip() and t.isprintable() and len(t) <= 21 for t in s[2:])
        for s in seq
    ):
        raise ValueError("Provide three short captions for each stage")
    seg, groove = axis["segments"], config["groove"]
    rows = ctx["coordinates"]
    i = seg.index(groove)
    if not (0 < i < len(rows) - 1 and rows[i]["x"] < rows[i + 1]["x"] <= rows[i - 1]["x"]):
        raise ValueError("Expected an internal groove between descending diameter bands")
    if (
        axis["bore"] not in ops[2]["creates"]
        or groove not in ops[4]["creates"]
        or not set(seg) - {groove} <= set(ops[3]["creates"])
    ):
        raise ValueError("Stage sequence disagrees with the control owners")
    return i


def _part(ctx, state, x, y, slot, mark):
    """Use role colours. Rough dimensions are deliberately exaggerated."""
    rows = ctx["coordinates"]
    top = max(r["x"] for r in rows)
    scale = 200 / float(rows[-1]["s1"])
    dy = 25 / float(top)
    d = float(ctx["req"]["nominal_mm"]["bore"]) * dy
    g = rows[slot]
    a, b = float(g["s0"]) * scale, float(g["s1"]) * scale
    raw = state == "blank"
    rough = state in ("rough", "bore")
    cut = state in ("groove", "inspect")
    gap = 0 if raw else d * 0.68 if state == "rough" else d
    edges = []
    for i, r in enumerate(rows):
        if i == slot and not cut:
            continue
        end = b if i + 1 == slot and not cut else float(r["s1"]) * scale
        level = float(r["x"]) * dy + (3 if rough else 0)
        edges.extend([(float(r["s0"]) * scale, level), (end, level)])
    if raw:
        edges = [(0, 31), (200, 31)]
    left, right = (-5, 205) if raw or rough else (0, 200)
    edges[0], edges[-1] = (left, edges[0][1]), (right, edges[-1][1])
    out = [f'<g transform="translate({x} {y})" stroke-linejoin="round">']
    for sign in (-1, 1):
        line = " ".join(f"{u:.2f},{h * sign:.2f}" for u, h in edges)
        points = f"{left},{sign * gap:.2f} {line} {right},{sign * gap:.2f}"
        out.append(f'<polygon points="{points}" stroke="#3b5868" fill="#e0e8eb" stroke-width="1.1"/>')
        if not mark:
            continue
        if state in ("rough", "turn"):
            out.append(f'<polyline points="{line}" stroke="#007461" fill="none" stroke-width="2.6"/>')
        if state in ("bore", "rough"):
            out.append(f'<path d="M{left} {sign*gap:.2f}H{right}" stroke="#007461" stroke-width="2.6"/>')
        if state == "groove":
            levels = [sign * float(rows[j]["x"]) * dy for j in (slot - 1, slot, slot + 1)]
            out.append(
                f'<path d="M{a:.2f} {levels[0]:.2f}V{levels[1]:.2f}H{b:.2f}V{levels[2]:.2f}" '
                'stroke="#007461" fill="none" stroke-width="2.6"/>'
            )
    out.append('<path d="M-11 0H211" stroke="#406375" stroke-width=".9" stroke-dasharray="16 4 2 4"/>')
    if mark:
        checks = {
            "blank": [(left, -31), (right, -31)],
            "rough": [(40, -gap), (182, -gap)],
            "bore": [(22, -gap), (100, -gap), (178, -gap)],
            "turn": [(12, -edges[0][1]), (188, -edges[-1][1])],
            "groove": [((a + b) / 2, -float(g["x"]) * dy), (200, -edges[-1][1])],
            "inspect": [(12, -edges[0][1]), (100, -gap), (188, -edges[-1][1])],
        }
        for u, v in checks[state]:
            out.append(
                f'<circle cx="{u:.2f}" cy="{v:.2f}" r="3.1" stroke="#ac4c0b" '
                'fill="#fff" stroke-width="1.8"/>'
            )
        if state in ("turn", "groove"):
            out.append(
                '<text x="-21" y="5" fill="#12384a">L</text>'
                '<text x="213" y="5" fill="#12384a">R</text>'
            )
    return "".join(out) + "</g>"


def stages(ctx, fmt):
    config = ctx["plan"].get("stages")
    if config is None:
        return None
    i = _check(ctx, config)
    groove = ctx["coordinates"][i]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="540" '
        'viewBox="0 0 1040 540" role="img" aria-label="六序接收与转序状态示意">'
        '<rect width="1040" height="540" fill="white"/>'
        '<g font-family="Segoe UI,Microsoft YaHei,Noto Sans CJK SC,sans-serif" font-size="14" fill="#143246">'
        '<rect width="1040" height="34" fill="#e9f1f4"/>'
        '<g font-weight="bold"><text x="12" y="23">工序 / 本序目标</text>'
        '<text x="278" y="23">接收状态</text><text x="566" y="23">转序状态</text>'
        '<text x="744" y="23">处理要点与复测</text></g>'
    ]
    previous = None
    for index, (op, state, title, goal, check) in enumerate(config["sequence"]):
        y = 72 + 76 * index
        parts.append(
            f'<g id="{state}"><path d="M0 {y+38}H1040" stroke="#bdcdd4"/>'
            f'<text x="12" y="{y-6}" font-weight="bold" fill="#00634e">{e(op)}</text>'
            f'<text x="12" y="{y+15}">{e(title)}</text>'
        )
        if previous:
            parts.append(_part(ctx, previous, 208, y, i, False))
        else:
            parts.append(f'<text x="263" y="{y+5}">毛坯方案待核</text>')
        parts.append(
            f'<path d="M433 {y}h26l-6 -5m6 5l-6 5" stroke="#66848d" stroke-width="2" fill="none"/>'
        )
        parts.append(_part(ctx, state, 495, y, i, True))
        parts.append(
            f'<text x="744" y="{y-5}">{e(goal)}</text>'
            f'<text x="744" y="{y+16}" fill="#526773">{e(check)}</text></g>'
        )
        previous = state
    parts.append(
        f'<text x="12" y="511" fill="#00634e">{e(ctx["req"]["drawing"])} · '
        f'{e(ctx["req"]["revision"])}　槽左壁 Z右 {fmt(groove["zr0"])} mm　'
        f'槽右壁 Z右 {fmt(groove["zr1"])} mm　槽底 X 直径 {fmt(groove["x"])} mm</text>'
        '<text x="12" y="534" fill="#8c4505">教学示意，禁止加工。绿色为本序加工区，橙圈为复测示例。'
        "粗坯和中间状态均不按比例，轮廓不可取数。</text></g></svg>"
    )
    return "".join(parts)
