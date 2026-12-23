"""Read ordinary DXF model space and cross-check explicit drawing evidence."""

from collections import Counter, defaultdict
import hashlib
from html import escape
import json
import math
from pathlib import Path
import re

from .drawing import SPINDLE_SHA256


def _tag(entity):
    if entity.has_xdata("GBMECH"):
        return next((v.value for v in entity.get_xdata("GBMECH") if v.code == 1000), "")
    return ""


def _txt(entity):
    if entity.dxftype() in {"TEXT", "MTEXT", "ATTDEF", "ATTRIB"}:
        return entity.plain_text()
    if entity.dxftype() == "TOLERANCE":
        return entity.dxf.get("content", "")
    return None


def _number(x):
    if type(x) not in (float, int) or not math.isfinite(x):
        raise ValueError("A finite number is required")
    return round(x, 9)


def _xy(p):
    return [_number(p[0]), _number(p[1])]


def _dim(entity, issue, warn):
    attr = entity.dxf
    block = entity.get_geometry_block()
    display = [] if block is None else [s for e in block if (s := _txt(e)) is not None]
    text = attr.get("text", "")
    kind = entity.dimtype
    key = _tag(entity) or attr.handle
    row = dict(
        handle=attr.handle,
        id=_tag(entity),
        dimtype=kind,
        template=text,
        block=attr.get("geometry", ""),
        display=display,
        raw=None,
        factor=None,
        measured=None,
        points=[],
    )
    if text and "<>" not in text:
        warn(
            "literal_text" if text.strip() else "suppressed_text",
            key,
            "尺寸文字为固定值，几何更改后须复核" if text.strip() else "尺寸数值已隐藏",
        )
    if not display:
        warn("empty_graphics", key, "缺少可回读的尺寸显示文字")
    if kind not in (0, 1, 3, 4):
        warn("unsupported_dimension", key, "角度、坐标或特殊尺寸须另行量取")
        return row

    # ezdxf gives the unscaled measurement along the dimension line. Do not use
    # endpoint distance for rotated linear dimensions with staggered origins.
    try:
        raw = float(entity.get_measurement())
        factor = float(entity.override().get("dimlfac", 1.0))
        if kind in (0, 1):
            row["points"] = [_xy(attr.defpoint2), _xy(attr.defpoint3)]
        if not math.isfinite(raw) or not math.isfinite(factor):
            raise ValueError("nonfinite dimension")
        row.update(raw=_number(raw), factor=factor)
    except (LookupError, TypeError, AttributeError, ValueError, ArithmeticError):
        issue("measurement", key, "无法从定义点和尺寸样式还原尺寸")
        return row
    if factor <= 0:
        warn("factor", key, "非正 DIMLFAC 需按所在空间和样式另行解释")
        return row
    row["measured"] = _number(abs(raw) * factor)
    if factor != 1:
        warn("scaled", key, f"已按 DIMLFAC={factor:g} 换算，核实图纸比例和单位")
    if raw == 0:
        warn("zero_length", key, "尺寸的量取结果为零")
    if display:
        # Only compare a plain, unambiguous decimal. Leave complex formats to
        # an explicit expected display list or the human reader.
        match = re.fullmatch(
            r"(?:Ø|⌀|Φ|R)?\s*(\d+(?:\.\d+)?)(?:\s*±\s*\d+(?:\.\d+)?)?",
            display[0].strip(),
        )
        if match:
            token = match.group(1)
            places = len(token.partition(".")[2])
            if abs(float(token) - row["measured"]) > 0.5 * 10**-places + 1e-7:
                issue("display_value", key, "显示块中的名义数值与定义点换算结果不一致")
        elif not text.strip() or text.strip() == "<>":
            warn("formatted_text", key, "显示格式需要人工核实，未自动解析名义数值")
    return row


def _example_requirements(model):
    """Derive independent station and bore distances from the projected solid."""
    from .draw_spindle import verify

    verify(model)
    rows = model["verified_stations_mm"]
    pos = [s[0] for s in rows] + [rows[-1][1]]
    od = [s[2] for s in rows]
    (bore,) = (s["diameter_mm"] for s in model["cylinders"] if s["internal"])
    # The drawing origin and controlled extension points belong to DS-002 B.
    # Their agreement matters even if both origins move by the same amount.
    points = [
        [69 + x, 155 + h / 2]
        for x, h in zip(pos, [*od[:3], od[2], od[3], od[5], od[5]])
    ]
    out = {}
    for i, (left, right) in enumerate(
        [(0, 6), (0, 1), (0, 2), (2, 3), (5, 6), (4, 5)], 1
    ):
        width = pos[right] - pos[left]
        suffix = "±0.10" if i == 1 else "±0.05"
        out[f"C{i:02}"] = dict(
            nominal=width,
            template="<>" + suffix,
            display=[f"{width:g}" + suffix],
            points=[points[left], points[right]],
        )
    for i, (d, x) in enumerate(
        zip(od + [bore], [69, 340, 340, 188, 236.5, 275, 69]), 1
    ):
        key = "C07" if i == 7 else f"D{i:02}"
        tail = ["0", "−0.02"] if i in (1, 6) else ["+0.02", "0"] if i == 7 else []
        out[key] = dict(
            nominal=d,
            template="Ø<>" + (" " + "/".join(tail) if tail else ""),
            display=[f"Ø{d:g}", *tail],
            points=[[x, 155 - d / 2], [x, 155 + d / 2]],
        )
    # A is the separate datum label in C08, not a cylindricity reference.
    for i, labels in enumerate(
        [
            ["0.01", "A"],
            ["0.02", "A"],
            ["0.02", "A"],
            ["Ra 1.6"],
            ["Ra 1.6"],
            ["Ra 1.6"],
            ["Ra 3.2", "(", ")"],
        ],
        8,
    ):
        out[f"C{i:02}"] = dict(labels=labels)
    return out


def _edge(kind, points, radius=None):
    pts = tuple(tuple(round(c, 5) for c in p[:2]) for p in points)
    return kind, min(pts, pts[::-1]), None if radius is None else round(radius, 5)


def _outlines(model, entities, issue):
    """Compare plotted visible curves, including multiplicity and placement."""
    expected, actual = Counter(), Counter()
    for view in model["views"].values():
        ox, oy = view["sheet_center_mm"]
        scale = view["scale"]

        def xy(p):
            return ox + p[0] * scale, oy + p[1] * scale

        for curve in view["visible"]:
            if curve["type"] == "circle":
                edge = _edge("CIRCLE", [xy(curve["center"])], curve["radius"] * scale)
            else:
                pts = list(map(xy, curve["points"]))
                edge = _edge("LINE" if len(pts) == 2 else "LWPOLYLINE", pts)
            expected[edge] += 1
    for e in entities:
        if e.dxf.layer != "VISIBLE":
            continue
        typ, attr = e.dxftype(), e.dxf
        if typ == "LINE":
            edge = _edge(typ, [tuple(attr.start), tuple(attr.end)])
        elif typ == "CIRCLE":
            edge = _edge(typ, [tuple(attr.center)], attr.radius)
        elif typ == "LWPOLYLINE" and not e.has_arc:
            edge = _edge(typ, e.get_points("xy"))
        else:
            issue("curve_type", attr.handle, "VISIBLE 层存在未预期的曲线类型")
            continue
        actual[edge] += 1
    lost, extra = sum((expected - actual).values()), sum((actual - expected).values())
    if lost or extra:
        issue(
            "outline",
            "VISIBLE",
            f"相较投影记录缺少 {lost} 条，多出 {extra} 条，核查偏移或重复",
        )
    return dict(
        expected=sum(expected.values()),
        actual=sum(actual.values()),
        missing=lost,
        extra=extra,
    )


def _controls(model, entities, dims, issue, warn):
    handles = model.get("annotation_handles", {})
    sample = (
        model.get("example") is True and model.get("source_sha256") == SPINDLE_SHA256
    )
    requirements = (
        _example_requirements(model) if sample else model.get("requirements", {})
    )
    if not isinstance(handles, dict) or not isinstance(requirements, dict):
        raise ValueError("Expected a requirements object or annotation_handles")
    if not requirements and not handles:
        warn("no_requirements", "", "无独立要求清单，无法判断特征和尺寸是否齐全")
        return []
    by_handle = {e.dxf.handle: e for e in entities}
    tagged = defaultdict(list)
    for e in entities:
        if _tag(e):
            tagged[_tag(e)].append(e.dxf.handle)
    lookup = {row["handle"]: row for row in dims}
    rows = []
    for key in sorted(set(handles) | set(requirements)):
        spec = requirements.get(key, {})
        if not isinstance(spec, dict):
            raise ValueError("Expected a requirement object")
        need = handles.get(key, [spec["handle"]] if "handle" in spec else tagged[key])
        if not isinstance(need, list) or any(not isinstance(h, str) for h in need):
            raise ValueError("Expected DXF handles as strings")
        need = [h.upper() for h in need]
        if len(set(need)) != len(need):
            raise ValueError("Repeated handle in a requirement")
        existing = [h for h in need if h in by_handle]
        if not need or len(existing) != len(need):
            issue(
                "missing_entity", key, "缺少指定图元，请检查是否删除、炸开或句柄已改变"
            )
        if (key in handles or tagged[key]) and set(tagged[key]) != set(need):
            issue("tag_mismatch", key, "编号与 GBMECH 扩展数据的句柄集合不一致")
        if any(_tag(by_handle[h]) not in ("", key) for h in existing):
            issue("other_id", key, "指定图元属于另一个要求编号")
        found = [lookup[h] for h in existing if h in lookup]
        labels = [s for h in existing if (s := _txt(by_handle[h])) is not None]
        rows.append(
            dict(
                id=key,
                handles=need,
                found=existing,
                expected=spec,
                labels=labels,
                measured=[r["measured"] for r in found],
            )
        )
        if "labels" in spec and Counter(spec["labels"]) != Counter(labels):
            issue("symbol_text", key, "符号或注释的文字与要求清单不一致")
        if "nominal" not in spec:
            if "labels" not in spec:
                warn("link_only", key, "仅比对编号和句柄，未提供尺寸或文字要求")
            continue
        if len(found) != 1:
            issue("dimension_count", key, f"应有一项尺寸，实际为 {len(found)} 项")
            continue
        row = found[0]
        expected = _number(spec["nominal"])
        if row["measured"] is None or abs(row["measured"] - expected) > 1e-6:
            issue(
                "nominal",
                key,
                f"定义点换算值 {row['measured']} 与要求 {expected:g} 不符",
            )
        if "template" in spec and row["template"] != spec["template"]:
            issue("template", key, "数值占位符或偏差文字模板已改变")
        if "display" in spec and row["display"] != spec["display"]:
            issue("display", key, "显示块中的名义值、偏差或排版文字已改变")
        if "points" in spec:
            pts = spec["points"]
            if len(pts) != 2 or any(len(p) != 2 for p in pts):
                raise ValueError("Expected two ordered XY points")
            if len(row["points"]) != 2 or any(
                math.dist(_xy(a), b) > 1e-6 for a, b in zip(pts, row["points"])
            ):
                issue(
                    "origins", key, "尺寸界线起点不符，即使测量结果相同也需查定位基准"
                )
    for key in set(tagged) - set(handles) - set(requirements):
        warn("extra_id", key, "新增的 GBMECH 编号未写入清单")
    return rows


def _read(doc, model):
    issues, warnings = [], []

    def issue(code, ref, message):
        issues.append(dict(code=code, ref=ref, message=message))

    def warn(code, ref, message):
        warnings.append(dict(code=code, ref=ref, message=message))

    entities = list(doc.modelspace())
    counts = Counter(e.dxftype() for e in entities)
    layer_count = Counter(e.dxf.layer for e in entities)
    dims, notes, layers = [], [], []
    axis = cut = hatch = 0
    for layer in doc.layers:
        name = layer.dxf.name
        visible = not (layer.is_off() or layer.is_frozen())
        print_layer = bool(layer.dxf.get("plot", 1))
        layers.append(
            dict(
                name=name,
                count=layer_count[name],
                visible=visible,
                plot=print_layer,
                linetype=layer.dxf.linetype,
            )
        )
        if layer_count[name] and (not visible or not print_layer):
            warn("hidden_layer", name, "此层关闭、冻结或禁止打印，打印图可能缺少内容")
    for ent in entities:
        typ, attr = ent.dxftype(), ent.dxf
        if attr.get("invisible", 0):
            warn("hidden_entity", attr.handle, "图元带隐藏标记")
        if typ == "DIMENSION":
            dims.append(_dim(ent, issue, warn))
        line = _txt(ent)
        if line is not None:
            notes.append(
                dict(
                    handle=attr.handle,
                    id=_tag(ent),
                    layer=attr.layer,
                    kind=typ,
                    text=line,
                )
            )
        if typ == "HATCH":
            hatch += 1
        if typ in {"LINE", "LWPOLYLINE", "POLYLINE", "XLINE"}:
            names = attr.layer.upper() + " " + attr.linetype.upper()
            axis += int(
                any(x in names for x in ("AXIS", "CENTER", "CENTRE", "中心线", "轴线"))
            )
            cut += int(any(x in names for x in ("CUT", "剖切")))
            hatch += int(any(x in names for x in ("SECTION", "HATCH", "剖面线")))
    if not dims:
        warn("no_dimensions", "", "未读到模型空间尺寸实体，可能是待标注图或已炸开")
    if not axis:
        warn("no_axis", "", "未识别出中心线候选，检查图层、线型和表达需求")
    if counts["INSERT"] or len(doc.layouts) > 2:
        warn("scope", "", "另有块参照或多布局，须另查嵌套内容与图纸空间")
    if doc.units != 4:
        warn("units", "", "未声明毫米单位，按图形单位报告，确认后方可比较")
    outlines = None
    if model.get("views") and "source_sha256" in model:
        if doc.units != 4 and model.get("units") == "mm":
            issue("unit_mismatch", "", "投影要求使用毫米，DXF 单位不符")
        outlines = _outlines(model, entities, issue)
    if model.get("example") is True and model.get("source_sha256") == SPINDLE_SHA256:
        if (axis, cut, hatch) != (3, 2, 120):
            issue("linework", "", "样例中心线、剖切线或剖面线数量改变，核对打印图")
    if "dimension_count" in model and model["dimension_count"] != len(dims):
        issue("total", "", "尺寸实体总数与原投影记录不一致")
    controls = _controls(model, entities, dims, issue, warn)
    return dict(
        release=False,
        units_code=int(doc.units),
        entities=dict(counts),
        summary=dict(
            dimensions=len(dims),
            controls=len(controls),
            texts=len(notes),
            center_candidates=axis,
            cut_candidates=cut,
            hatch_candidates=hatch,
            issues=len(issues),
            warnings=len(warnings),
        ),
        issues=issues,
        warnings=warnings,
        layers=layers,
        dimensions=dims,
        notes=notes,
        controls=controls,
        outlines=outlines,
    )


def _html(report):
    def table(title, columns, values):
        rows = ["<h2>" + title + "</h2><div><table><thead><tr>"]
        rows += ["<th>" + label + "</th>" for label in columns.values()]
        rows.append("</tr></thead><tbody>")
        for item in values:

            def cell(v):
                if isinstance(v, (list, dict)):
                    v = json.dumps(v, ensure_ascii=False)
                return "<td>" + escape(str(v)) + "</td>"

            rows.append("<tr>" + "".join(cell(item[k]) for k in columns) + "</tr>")
        rows.append("</tbody></table></div>")
        return "".join(rows)

    summary = report["summary"]
    findings = dict(code="类型", ref="编号或句柄", message="需核对的证据")
    return "".join(
        [
            """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>DXF 复核</title>
<style>body{margin:2rem auto;max-width:1240px;padding:0 16px;font:15px/1.6 system-ui,sans-serif;
color:#18354a}h2{font-size:18px;margin:22px 0 5px}strong{color:#046b5b}div{overflow:auto}
table{min-width:100%;border-collapse:collapse}th{background:#16374c;color:white;text-align:left}
td,th{padding:6px 10px;white-space:nowrap}tr:nth-child(even){background:#eef4f7}
input{padding:9px;box-sizing:border-box;width:100%;max-width:440px}small{overflow-wrap:anywhere}
</style><h1>DXF 模型空间复核</h1>""",
            f"<strong>尺寸 {summary['dimensions']} · 要求 {summary['controls']} · "
            f"待查差异 {summary['issues']} · 提示 {summary['warnings']}</strong>",
            f"<p>中心线候选 {summary['center_candidates']}　剖切线候选 {summary['cut_candidates']}　"
            f"剖面线或填充候选 {summary['hatch_candidates']}　单位码 {report['units_code']}</p>",
            "<p>仅核对模型空间顶层图元与指定清单。文字和句柄吻合不能证明符号指向、图样完整或实物合格。"
            "请复查打印图、本次基准、复杂样式与未展开的块。</p>",
            "<p><small>DXF SHA-256 " + report["sha256"] + "</small></p>",
            '<input id="q" type="search" placeholder="筛选全部表格，例如 C05、AXIS、Ra" aria-label="检索">',
            table("待查差异", findings, report["issues"]),
            table("复核提示", findings, report["warnings"]),
            table(
                "要求与证据",
                dict(
                    id="特性",
                    handles="要求句柄",
                    found="读到句柄",
                    measured="量取值",
                    labels="符号文字",
                    expected="要求",
                ),
                report["controls"],
            ),
            table(
                "尺寸",
                dict(
                    id="特性",
                    handle="句柄",
                    raw="原始量取",
                    factor="DIMLFAC",
                    measured="换算值",
                    template="文字模板",
                    display="显示块",
                    points="定义点 XY",
                ),
                report["dimensions"],
            ),
            table(
                "图层",
                dict(
                    name="名称",
                    count="模型图元",
                    linetype="线型",
                    visible="显示",
                    plot="可打印",
                ),
                report["layers"],
            ),
            table(
                "文字和标注",
                dict(id="特性", handle="句柄", layer="图层", kind="类型", text="内容"),
                report["notes"],
            ),
            """<script>
const q=document.getElementById('q');
q.oninput=()=>{for(const r of document.querySelectorAll('tbody tr'))
r.hidden=!r.textContent.toLowerCase().includes(q.value.trim().toLowerCase())};
</script></html>""",
        ]
    )


def review(path: Path, output: Path, *, projection: Path | None = None) -> dict:
    """Inspect a trusted DXF without writing it. Only create fresh report files."""
    path, output = Path(path), Path(output)
    if path.suffix.lower() != ".dxf" or not path.is_file():
        raise ValueError("Choose an existing DXF")
    results = [output / ("dxf-review." + suffix) for suffix in ("json", "html")]
    if any(p.exists() or p.is_symlink() for p in results):
        raise FileExistsError("Choose an unused report location")
    try:
        import ezdxf
    except ImportError as exc:
        raise RuntimeError("Install ezdxf>=1.4,<2 to read DXF files") from exc
    reference = Path(projection).read_bytes() if projection is not None else None
    model = {} if reference is None else json.loads(reference.decode("utf-8-sig"))
    if not isinstance(model, dict):
        raise ValueError("Expected a projection or requirements object")
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    try:
        doc = ezdxf.readfile(path)
        report = _read(doc, model)
    except (
        ezdxf.DXFError,
        LookupError,
        TypeError,
        AttributeError,
        ArithmeticError,
    ) as exc:
        raise ValueError(
            f"DXF or reference data could not be interpreted ({type(exc).__name__})"
        ) from exc
    if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
        raise ValueError("The DXF changed during review")
    report.update(
        sha256=sha,
        reference_sha256=(
            hashlib.sha256(reference).hexdigest() if reference is not None else None
        ),
    )
    payload = json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2)
    output.mkdir(parents=True, exist_ok=True)
    for dest, content in zip(results, (payload, _html(report))):
        with dest.open("x", encoding="utf-8", newline="\n") as f:
            f.write(content + "\n")
    return report
