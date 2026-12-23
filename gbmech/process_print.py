"""Offline screen and print layout for the process review packet."""

from html import escape

STYLE = """
*{box-sizing:border-box}
@page{size:A4 landscape;margin:10mm}
body{margin:0;font:14px/1.5 "Segoe UI","Microsoft YaHei","Noto Sans CJK SC",sans-serif;
background:#e9eef0;color:#183448;font-variant-numeric:tabular-nums}
nav{display:flex;gap:22px;align-items:center;padding:12px 4vw;background:#112b41;color:white;
position:sticky;top:0;z-index:2}
a{color:#acebdd;text-decoration:none}a:hover{text-decoration:underline}
button{margin-left:auto;padding:6px 13px;border:1px solid #7896ac;background:none;
border-radius:4px;color:white;cursor:pointer}
main{overflow:auto;padding:22px}
article{scroll-margin:68px;width:277mm;min-height:188mm;padding:0;
background:white;display:flex;flex-direction:column;break-after:page;margin:0 auto 24px;
box-shadow:0 2px 18px #1232;border-top:1.4mm solid #183448;font-size:10pt}
article:last-child{break-after:auto}
header,footer,.meta,.pair,.line,.note{display:flex;gap:3mm}
header{align-items:center;justify-content:space-between;padding:3mm 0;
border-bottom:1px solid #274456;margin-bottom:3mm}
header div:last-child,footer span:last-child{margin-left:auto;text-align:right}
header b{font:700 10pt Consolas,monospace;letter-spacing:.6pt;color:#056958}
h1{font-size:16pt;margin:0;line-height:1.25}h2{font-size:11pt;margin:2.5mm 0 1.4mm;color:#046356}
h3{margin:0;font-size:13.5pt}p{margin:0 0 2mm}strong{color:#00604f}
small,footer,.meta{font-size:9pt;color:#415b69}
footer{align-items:center;margin-top:auto;padding:2.1mm 0 0;border-top:1px solid #73848c}
.safety{color:#8c4505;font-weight:600}
.meta{justify-content:space-between;flex-wrap:wrap;margin-bottom:3mm}
table{border-collapse:collapse;width:100%;font-size:9.6pt;margin:0 0 3mm;line-height:1.45}
td,th{border:1px solid #9daeb5;padding:1.65mm 2mm;text-align:left;overflow-wrap:anywhere}
th{background:#eaf1f4;color:#213f4c;font-weight:600}
td:first-child{color:#056958;font-weight:600}
tr{break-inside:avoid}
.note{border-left:1mm solid #08735f;background:#eef7f5;padding:2.1mm 3mm;
margin:0 0 2mm;align-items:start}
.note b{white-space:nowrap;color:#096658}
.note.hold{border-color:#aa601a;background:#fff6e8}
.note.hold b{color:#8c4505}
.note code{overflow-wrap:anywhere}
.pair{gap:5mm}
.pair>div{flex:1;min-width:0}
.op{border:1px solid #96acb6;padding:3.5mm 4mm;margin-bottom:3mm}
.op h3 span{padding:0 2mm 0 0;color:#056958}
.op .tool{color:#44606f;border-bottom:1px solid #c8d5d8;padding:1mm 0 2mm}
ol{margin:1mm 0 3mm;padding-left:6mm}
li{margin-bottom:1.3mm}li::marker{font-weight:600;color:#086555}
.line{font-size:9.7pt;margin-top:1mm}.line b{white-space:nowrap}
.op .note{margin:3mm 0}
.audit{font-family:Consolas,monospace;font-size:9.3pt;word-break:break-all}
.sheet td{height:9.7mm;padding:1.3mm 2mm}
.sheet td:nth-child(5){width:76mm}.sheet td:nth-child(6){width:35mm}
.sheet td:nth-child(7){width:25mm}
svg{width:100%;height:56mm;display:block;margin:0 0 2mm}
.sign{border-bottom:1px solid #627985;color:#486470;padding:1mm 0 2mm;margin:1mm 0 3mm}
svg[aria-label^="六序"]{height:auto;max-height:146mm}
@media screen{article{padding:0 8mm 6mm;width:293mm;min-height:194mm}}
@media(max-width:700px){nav{font-size:12px;gap:9px;flex-wrap:wrap}nav>b{display:none}
main{padding:8px}article{width:100%;min-width:0;padding:2mm;font-size:10pt}h1{font-size:14pt}
header,footer,.meta,.pair{flex-wrap:wrap}header div:last-child,footer span:last-child{margin-left:0;text-align:left}
.pair{display:block}.scroll{overflow:auto}table{min-width:790px}svg{height:auto}}
@media print{body{background:white}main{padding:0;overflow:visible}
nav{display:none}article{box-shadow:none;margin:0}*{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
"""


def e(value):
    return escape(str(value))


def table(header, rows, cls=""):
    headings = "".join(f"<th>{e(label)}</th>" for label in header.split())
    lines = "".join("<tr>" + "".join(f"<td>{e(v)}</td>" for v in row) + "</tr>" for row in rows)
    return (
        f'<div class="scroll"><table class="{cls}"><thead><tr>{headings}</tr></thead>'
        f"<tbody>{lines}</tbody></table></div>"
    )


def note(title, content, hold=False):
    return (
        f'<div class="note{" hold" if hold else ""}"><b>{e(title)}</b>' f"<span>{e(content)}</span></div>"
    )


def grouped(rows, count):
    return [rows[i : i + count] for i in range(0, len(rows), count)]


def join(ids):
    return "、".join(ids) or "—"


def profile(rows, req, fmt):
    """Nominal finished workpiece, keyed by axial bands. No cutter path."""
    scale = min(630 / float(rows[-1]["s1"]), 142 / max(float(r["x"]) for r in rows))
    base = (980 - float(rows[-1]["s1"]) * scale) / 2
    cy = 106
    last = 980 - base
    hole = float(req["nominal_mm"]["bore"]) * scale / 2
    pieces = []
    for sign in (-1, 1):
        coords = [(base, cy + sign * hole)]
        for r in rows:
            y = cy + sign * float(r["x"]) * scale / 2
            coords.extend((base + float(r[k]) * scale, y) for k in ("s0", "s1"))
        coords.append((last, cy + sign * hole))
        points = " ".join(f"{x:.2f},{y:.2f}" for x, y in coords)
        pieces.append(
            f'<polygon points="{points}" fill="url(#hatch)" stroke="#153849" stroke-width="2"/>'
        )
    for i, row in enumerate(rows):
        x = base + float(row["s0"] + row["s1"]) * scale / 2
        y = cy - float(row["x"]) * scale / 2
        label_x = x if len(rows) <= 6 else base + (last - base) * (i + 0.5) / len(rows)
        pieces.append(
            f'<path d="M{label_x:.2f},22 L{x:.2f},{y:.2f}" stroke="#047766"/>'
            f'<text x="{label_x:.2f}" y="17">{e(row["id"])}</text>'
        )
    return (
        f'<svg viewBox="0 0 980 204" role="img" aria-label="按成品尺寸生成的轴向位置示意">'
        '<defs><pattern id="hatch" patternUnits="userSpaceOnUse" width="8" height="8">'
        '<path d="M0 8L8 0" stroke="#8dabad"/></pattern></defs>'
        '<g text-anchor="middle" fill="#056958" font-size="15" font-weight="600">'
        + "".join(pieces)
        + f'<text x="{base-74:.2f}" y="93">← +Z 左</text>'
        f'<text x="{last+74:.2f}" y="93">+Z 右 →</text>'
        '<path d="M40 106 H940" stroke="#193745" stroke-dasharray="24 5 4 5"/>'
        f'<text x="490" y="198">成品轴向位置示意　内孔 Ø{e(fmt(req["nominal_mm"]["bore"]))}'
        "　按表中名义值绘制</text></g></svg>"
    )


def route(ctx, rows):
    req, plan = ctx["req"], ctx["plan"]
    intro = note(
        "输入基线",
        f'{req["part"]}　{req["material"]}　尺寸用 mm，Ra 用 μm。'
        f'共 {len(plan["operations"])} 序、{len(ctx["owners"])} 项要求、'
        f'{len(ctx["inspection"])} 个首检记录位。测量数据与审批栏留空。',
    )
    route_rows = [
        [o["id"], o["name"], o["equipment"], join(o["uses"]), join(o["establish"]), o["why"]]
        for o in rows
    ]
    body = table("工序 工作内容 设备候选 沿用 建立 工序选择的依据", route_rows)
    ref_rows = [[key, f, desc] for key, (f, desc) in plan["references"].items()]
    if ref_rows:
        body += "<h2>定位与检验依据</h2>" + table("代号 关联项 取用方法", ref_rows)
    return (
        intro
        + body
        + note(
            "转序条件",
            "候选设备与工序需经实际能力验证。工艺路线不定义切削参数。"
            "每道工序核对接收状态、工装和复查项目，条件未落实时暂停转序。",
            True,
        )
    )


def operation(op):
    steps = "".join(f"<li>{e(step)}</li>" for step in op["steps"])
    detail = [("本序完成", join(op["creates"])), ("复查项目", join(op["recheck"]))]
    tags = "".join(f'<div class="line"><b>{name}</b><span>{e(val)}</span></div>' for name, val in detail)
    return (
        f'<div class="op"><h3><span>{e(op["id"])}</span>{e(op["name"])}</h3>'
        f'<div class="tool">{e(op["equipment"])}</div><h2>选择依据</h2><p>{e(op["why"])}</p>'
        f'<h2>定位与夹持</h2><p>{e(op["setup"])}</p>'
        f'<small>沿用　{e(join(op["uses"]))}　　建立　{e(join(op["establish"]))}</small>'
        f"<h2>工步顺序</h2><ol>{steps}</ol>{tags}" + note("转序复核", op["out"]) + "</div>"
    )


def coordinate_page(ctx, rows, fmt):
    def span(a, b):
        return f"{fmt(a)} → {fmt(b)}"

    rr = [
        [
            r["id"],
            r["name"],
            r["start"] + " → " + r["end"],
            fmt(r["x"]),
            span(r["zl0"], r["zl1"]),
            span(r["zr0"], r["zr1"]),
            r["chain"],
            fmt(r["width"]),
            f'{fmt(r["lo"])} ～ {fmt(r["hi"])}',
        ]
        for r in rows
    ]
    return (
        note(
            "坐标约定",
            "按左→右列区段，X 为直径。距左端 s，总长 L。左端复零 Z左 = −s，"
            "右端复零 Z右 = s − L，正向均朝工件外。翻面时分别核对起算端。",
        )
        + profile(ctx["coordinates"], ctx["req"], fmt)
        + table("编号 段 起止面 X Z左 Z右 宽度链 宽度 宽度极限", rr)
        + note(
            "计算边界",
            "尺寸链先抵消重复项，再对独立项取极限。推算宽度用于交叉核对。"
            "直接标注仍按原起算面验收。表中均为工件尺寸，未含刀补或机床偏置。",
            True,
        )
    )


def stock_page(ctx, rows, fmt):
    rr = [
        [
            r["id"],
            r["name"],
            r["source"] + " → " + r["owner"],
            f'{fmt(r["a"])} ～ {fmt(r["b"])}',
            r["final"],
            fmt(r["loss"]),
            fmt(r["minimum"]),
            f'{fmt(r["lo"])} ～ {fmt(r["hi"])}',
            fmt(r["margin"]),
        ]
        for r in rows
    ]
    summary = note(
        "仅供试算",
        "上序区间、单边损失和需求为设计者假设，单位 mm。"
        "未列出的表面、毛坯、热处理变形和每次装夹的余量均需补证。",
        True,
    )
    if rr:
        summary += table("编号 表面 转序 上序区间 终态要求 损失 需求 单边可用量 裕量", rr)
        for row in rows:
            summary += note(row["id"], row["basis"])
    summary += (
        "<h2>下界算法</h2><p>外圆取上序最小直径减终态最大直径。"
        "内孔取终态最小直径减上序最大直径。直径差除以 2 后减单边损失。"
        "单面坐标按材料侧方向取差，不除以 2。反向组合两端极限并加损失得到上界。</p>"
        "<p>裕量 = 单边可用量下界 − 假设需求。裕量为负时即使名义尺寸有料，也不能保证切净。</p>"
    )
    if ctx["issues"]:
        summary += note("发现缺口", "　".join(ctx["issues"]), True)
    return summary


def evidence(ctx):
    rows = [[name, sha] for name, sha in ctx["plan"]["sources"].values()]
    rows.append(["工艺输入 JSON", ctx["plan_sha256"]])
    return (
        "<h2>需补证的条件</h2>"
        + "".join(note(f"{n:02}", item, True) for n, item in enumerate(ctx["holds"], 1))
        + '<h2>输入版本核对</h2><div class="audit">'
        + table("输入文件 SHA-256", rows)
        + "</div>"
        + note(
            "范围",
            "哈希用于发现输入文件变化。检验清单由人从图样整理。"
            "导出前还需独立读图确认尺寸完整性、基准解释、加工可达性和检验方法。",
        )
    )


def inspection(ctx, rows):
    rr = [
        [r["mark"], r["surface"], f'{r["raw"]} {r["unit"]}', r["owner"], r["method"], "", ""]
        for r in rows
    ]
    return (
        f'<div class="meta"><span>终检工序　{e(ctx["plan"]["operations"][-1]["id"])}</span>'
        "<span>件号／批次　___________________</span><span>检验员　____________</span>"
        "<span>日期　____________</span></div>"
        + table("编号 检查位置 图样要求 完成工序 工具或方法 实测／记录号 复核", rr, "sheet")
        + '<div class="sign">仪器与校准记录　　　　　　　　　温度　　　　　　　　　'
        "测量不确定度　　　　　　　　　判定规则　　　　　　　　　</div>"
        + note("原始记录", "同类特征逐处填写，多截面读数附原始记录。实测、判定和复核由检验人员完成。")
    )


def render(ctx, fmt, diagram=None):
    req, plan = ctx["req"], ctx["plan"]
    pages = []
    ops = plan["operations"]
    for group in grouped(ops, 6):
        pages.append(("route", "工艺路线", "ROUTING", route(ctx, group)))
    if diagram:
        pages.append(("stages", "工序状态示意", "STAGES", diagram))
    for group in grouped(ops, 2):
        cards = '<div class="pair">' + "".join(map(operation, group)) + "</div>"
        pages.append(("ops", "工序卡", "OPERATIONS", cards))
    for group in grouped(ctx["coordinates"], 6):
        pages.append(("axis", "轴向坐标与尺寸链", "STATIONS", coordinate_page(ctx, group, fmt)))
    for group in grouped(ctx["allowances"], 5) or [[]]:
        pages.append(("stock", "单边余量试算", "ALLOWANCES", stock_page(ctx, group, fmt)))
    for group in grouped(ctx["inspection"], 10):
        pages.append(("inspect", "首件检验记录", "FIRST ARTICLE", inspection(ctx, group)))
    pages.append(("review", "待核项目与输入证据", "EVIDENCE", evidence(ctx)))
    links, sheets = {}, []
    identity = f'{req["drawing"]} · {req["revision"]}'
    for i, (anchor, title, en, body) in enumerate(pages, 1):
        links.setdefault(anchor, f'<a href="#p{i}">{title}</a>')
        sheets.append(
            f'<article id="p{i}"><header><div><b>{en}</b><h1>{title}</h1></div>'
            f'<div><b>{e(identity)}</b><br>{e(req["part"])}　{e(req["material"])}</div></header>{body}'
            f'<footer><span class="safety">教学评审稿　禁止加工</span>'
            f"<span>{e(identity)}　尺寸 mm　Ra μm</span><span>{i:02} / {len(pages):02}</span>"
            "</footer></article>"
        )
    return (
        '<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{e(identity)} · 工艺与首检</title><style>{STYLE}</style>"
        f'<nav><b>{e(identity)}</b>{"".join(links.values())}'
        '<button onclick="window.print()">打印 / PDF</button></nav>'
        f'<main>{"".join(sheets)}</main></html>'
    )
