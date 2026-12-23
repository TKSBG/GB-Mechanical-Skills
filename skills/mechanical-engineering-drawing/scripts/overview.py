"""Write an offline index. Use only known links and generated review counts."""

from html import escape


def page(out, report):
    dx, pdf = report["dxf"], report["pdf"]
    title = {
        "demo": "空心阶梯轴 · DS-002 / B",
        "shaft": "轴套尺寸审查",
        "part": "单件投影方案",
    }[report["mode"]]
    note = {
        "demo": "教学件。实测留空，独立读图、工装和测量条件待确认。",
        "shaft": "仅核对声明的尺寸。基准、形位、表面、技术条件及检验方案待评审。",
        "part": "投影候选。尚未设计尺寸、公差与技术要求，请先核对特征、视向和剖切位置。",
    }[report["mode"]]
    summary = [
        (dx["dimensions"], "可编辑尺寸"),
        (dx["controls"], "对照要求"),
        (dx["issues"], "DXF 差异"),
        (dx["warnings"], "DXF 提示"),
        (pdf["candidates"], "PDF 干涉候选"),
    ]
    if "inspection" in report:
        summary.append((report["inspection"]["pending"], "待实测记录"))
    groups = [
        (
            "01　图样与几何",
            [
                ("drawing.pdf", "A3 图纸"),
                ("drawing.dxf", "可编辑 DXF"),
                ("drawing.svg", "矢量预览"),
                ("projection.json", "模型投影记录"),
                (
                    "index.html",
                    "交互读图与工序" if "inspection" in report else "投影说明",
                ),
                ("after.pdf", "中望机械版对照图"),
                ("spindle.step", "源模型 STEP"),
            ],
        ),
        (
            "02　复核",
            [
                ("dxf-review.html", "尺寸与图元回读"),
                ("pdf-review.html", "图面干涉定位"),
                ("chain.json", "槽左壁距离极限链"),
                ("blind/sheet.pdf", "独立读图用图"),
                ("blind/prompt.txt", "独立读图任务"),
                ("blind/readback.md", "读图记录表"),
            ],
        ),
        (
            "03　加工",
            [
                ("route.json", "路线建议及待核项"),
                ("process.html", "工艺与检验卡"),
                ("stages.svg", "工序状态图"),
                ("coordinates.csv", "坐标表"),
                ("allowances.csv", "余量表"),
                ("process-review.json", "审查依据"),
            ],
        ),
        (
            "04　首件",
            [
                ("balloons.pdf", "首检圈号图"),
                ("balloons.csv", "圈号与检验点"),
                ("balloons.json", "圈号覆盖及间距"),
                ("first-article.csv", "空白实测表"),
                ("first-article-review.json", "待补记录"),
            ],
        ),
    ]
    cards = ""
    for head, links in groups:
        links = "".join(
            f'<a href="{href}">{escape(label)} <span>↗</span></a>'
            for href, label in links
            if (out / href).is_file()
        )
        if links:
            cards += "<section><h2>" + head + "</h2>" + links + "</section>"
    stats = "".join(f"<div><b>{v}</b>{k}</div>" for v, k in summary)
    scan = {
        0: "未检出候选，仍需按出图比例读图。",
        1: "存在待核位置，请逐一打开干涉定位记录。",
        3: "扫描受限，须人工核查打印图。",
    }[pdf["status"]]
    html = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
*{box-sizing:border-box}body{margin:0;background:#eef3f6;color:#122f40;font:15px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{background:#102e42;color:white;padding:28px 0 24px}main,article{width:min(1170px,93%);margin:auto}small{color:#7bdecb;font:600 13px monospace;letter-spacing:1.4px}
h1{font-size:clamp(24px,4vw,34px);margin:6px 0}p{margin:2px 0;color:#c6dfe7}nav{display:flex;flex-wrap:wrap;gap:12px;margin:22px 0}
nav div{background:white;flex:1;min-width:118px;padding:10px 16px;border-left:3px solid #2a9688;color:#547080;font-size:14px}b{font-size:28px;display:block;color:#123143;line-height:1.3}
aside{display:grid;grid-template-columns:2.6fr 1fr;gap:18px;align-items:start}figure{margin:0;position:sticky;top:12px}img,section{width:100%;border:1px solid #d3e2e7;background:white;border-radius:7px}
img{display:block;padding:6px}figcaption{color:#425c69;margin:10px 0}section{margin-bottom:14px;padding:12px 16px}h2{font-size:17px;margin:0 0 7px}
a{color:#086e68;display:block;text-decoration:none}section a{border-top:1px solid #edf1f5;padding:6px 0}a:hover{text-decoration:underline}span{float:right}
footer{padding:18px 0;font-size:13px;color:#557280}footer a{display:inline}@media(max-width:800px){aside{display:block}figure{position:static}}
</style>"""
    html += f"""<title>{title} · 工程图复核</title><header><article><small>GB MECHANICAL SKILLS　/　REVIEW</small>
<h1>{title}</h1><p>{note}</p></article></header><main><nav>{stats}</nav><aside>
<figure><a href="drawing.pdf"><img alt="当前矢量图纸，点击打开 PDF" src="drawing.svg"></a>
<figcaption>点击图纸打开 A3 PDF。{scan} 本页结果供设计复核，未经签审不得加工。</figcaption></figure>
<div>{cards}</div></aside><footer>图面与实体审查分别记录。<a href="review-manifest.json">查看文件校验清单 ↗</a></footer></main></html>"""
    (out / "review.html").write_text(html, encoding="utf8", newline="\n")
