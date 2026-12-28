# 机械工程图 Skill · 从 STEP 到加工与首检

作者与维护者 [TKSBG](https://github.com/TKSBG) · [项目主页](https://github.com/TKSBG/GB-Mechanical-Skills) · [引用](CITATION.cff) · [项目来源](AUTHORS.md)

**153 项标准**（146 项 GB/T 国标、7 项 JB/T 机械行标） · **4 种手册**（12 卷/册） · [15 个主题，165 条题录与查阅指引](catalog/README.md)

GB Mechanical Skills 让 AI 从 STEP 实体生成剖视图，按设计要求标注轴套，回读 DXF、检查打印图，再把图上的尺寸与加工工序和首检记录逐项对应。**一个总 Skill 即可在本地运行，无需启动 CAD 或 MCP。**

- **出图**　[带槽导向套](https://tksbg.github.io/GB-Mechanical-Skills/sleeve/review.html)从三维模型生成 11 个可编辑尺寸。删掉槽定位，哪怕槽宽还在，程序也会指出约束不足。
- **公差设计**　[两块支承面各自的测点高差只有 0.01 mm，为什么仍会超出 0.02 mm 的共同公差带？](docs/tolerance-walkthrough.md) 用同一组测点比较独立与共同公差带，再看基准、配合与尺寸链怎样影响装配。
- **审图**　[同时挪动两条尺寸界线](https://tksbg.github.io/GB-Mechanical-Skills/lab.html#location)，读数仍是 35 mm。脚本能查出起点偏移，还能在[粗糙度示例](docs/surface-review.md)中识别指错表面的 Ra 符号。
- **工艺与首检**　点选[阶梯轴上的 35±0.05](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C05)，从槽右壁追到 OP40 开槽和 OP50 复检。整套案例含 **6 道工序、20 个圈号、30 个检验点**。

[**下载总 Skill**](https://github.com/TKSBG/GB-Mechanical-Skills/releases/latest/download/mechanical-engineering-drawing.zip)　·　[**在线试 6 个审图实验**](https://tksbg.github.io/GB-Mechanical-Skills/lab.html)　·　[**19 个公差与测量算例**](skills/mechanical-engineering-drawing/references/calculations.md)　·　[13 个专题 Skill](#总技能与-13-个独立专题)　·　[在线查标准](https://tksbg.github.io/GB-Mechanical-Skills/?kind=standard)　·　[English](README.en.md)

[![DS-002 空心阶梯轴的三维模型与 STEP 重建图。青色尺寸分别控制环槽位置和宽度。](docs/spindle-step-to-drawing.png)](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C05)

[旋转三维模型](https://tksbg.github.io/DimSift/?lang=zh#spindle/model) → [点选剖视图上的尺寸](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C05) → [下载可编辑 DXF](https://tksbg.github.io/GB-Mechanical-Skills/workbench/drawing.dxf) → [查看 A3 成图](https://tksbg.github.io/GB-Mechanical-Skills/workbench/drawing.pdf) → [打开 11 页工艺与检验卡](https://github.com/TKSBG/GB-Mechanical-Skills/releases/latest/download/DS-002-process-and-inspection.pdf)

[查看教学件 DS-002/B 的完整图纸与报告](https://tksbg.github.io/GB-Mechanical-Skills/workbench/review.html)。左侧为 [DimSift 的模型预览](https://github.com/TKSBG/DimSift/tree/main/examples/spindle)，右侧为脚本生成的剖视与端视摘录。教学件同时提供了模型、已知设计要求和工艺方案。**换自己的模型**，可以先做投影，再按支持范围补入设计要求。[带槽导向套 GA-01](https://tksbg.github.io/GB-Mechanical-Skills/sleeve/review.html) 展示了这一步。

**资料库怎么用？** 在 [15 个资料专题](catalog/README.md#分题浏览)里按标准号、工艺、主编或图面问题检索。手册涵盖成大先《机械设计手册》第七版 6 卷、王先逵《机械加工工艺手册》第 3 版 4 卷，以及《实用机械加工工艺手册》《制造业质量检验员手册》各 1 册。随包提供题录、用途、核对日期和来源链接，正文与表值请查原书原标准。

## 没有出图 Skill，直接让 AI 调 CAD 会漏掉什么？

CAD 连接器能执行哪些动作，取决于它开放的接口。工程师还得决定该画哪些视图、标哪条尺寸、用什么依据、在哪个表面验收。**Skill 把这些决定写成步骤，脚本把其中可以量化的部分拿回来复查。**

下表用实际出图中遇到的失误和可复现的反例比较两种工作方式。没有做不同模型之间的成功率测试。

| 出图环节 | 直接画时容易遗漏 | 加入工作流后怎样验证 |
|---|---|---|
| 国标与样式 | 沿用旧模板，或看到新年份就换注法 | 按图样日期、合同和实施状态筛选标准，分别查表示法、参数和判定规则。保留[选版证据](catalog/README.md) |
| 三维投影 | 只画截平面交线，孔底或槽后缘消失 | 对保留侧再做一次消隐投影。[双孔连杆实例](https://github.com/TKSBG/DimSift/blob/main/docs/view-planning.md)里，单看截交得到 4 段，完整剖视还有两条锪孔底边 |
| 视图布局 | 视图都放得下，标完尺寸却压到图签。局部详图过大、缺取区边界 | [同一张图的两个方案](https://tksbg.github.io/GB-Mechanical-Skills/lab.html#layout)里，裸轮廓相隔 44 mm，标注包络却重叠 8 mm。另查投影对正、剖切索引、详图比例与尺寸归属 |
| 尺寸与坐标 | 槽宽有了，位置依旧可变。坐标表没说从哪端起算 | 从独立要求清单查槽宽、槽底直径和轴向定位。让尺寸界线同移 1 mm，[读数仍是 35，起点已错](https://tksbg.github.io/GB-Mechanical-Skills/lab.html#location) |
| 几何公差 | 框格文字正确，箭头却指反、轴线和表面混淆，或把共同要求拆开评定 | [检查箭尖和材料方向](https://tksbg.github.io/GB-Mechanical-Skills/lab.html#leader)，再核对基准顺序、公差带和测点。[两个面各差 0.01 mm，合起来可能超出 0.02 mm](docs/tolerance-walkthrough.md) |
| 表面结构 | Ra 值对，参数位置错，符号悬空，甚至落在相邻槽底 | 按指定目标线段核对符号尖端、长横线、文字和通用要求。[运行 6 个故障样例](docs/surface-review.md) |
| 机械版命令 | 能画出相似图形，却不清楚中望能否编辑、是否有关联 | 查工具清单、机械模块、命令提示和生成对象，保存重开后复核。[中望二级命令实录](https://github.com/TKSBG/zwcad-mechanical-mcp/blob/main/docs/native-commands.md) |
| 最终审图 | 设计者知道意图，容易替图纸补齐没写的条件 | 单独检查 DXF 实体、PDF 字形与图线，再请没有设计上下文的读者还原零件。[一次实际盲读](docs/review.md)发现通孔两端测头避让长度仍未确定 |

## 先用一个 Skill 跑通

解压 [mechanical-engineering-drawing.zip](https://github.com/TKSBG/GB-Mechanical-Skills/releases/latest/download/mechanical-engineering-drawing.zip)。使用 Codex 时，把同名文件夹放到 `~/.codex/skills/`，保留里面的 `SKILL.md`、`scripts`、`assets` 和 `references`。重新打开会话后可以这样交代任务。

> 用 $mechanical-engineering-drawing 读取这个轴套的 STEP 和设计要求。先选主视与剖切方案，再给出槽的定位、宽度和底径。逐项列出图面证据，找出还缺哪些配合和检测条件。把零件图、工艺卡和首检单分开交付。

也可以直接用命令行。在解压后的 `mechanical-engineering-drawing` 文件夹内，用 Python 3.12 虚拟环境运行。完整出图首次安装依赖，之后可以离线执行，无需打开 CAD 或连接 MCP。

```sh
python -m pip install -r scripts/requirements.txt
python scripts/draw.py demo --out out/spindle
python scripts/draw.py verify out/spindle
```

打开 `out/spindle/review.html`。要交纯零件图，取 `drawing.dxf` 和 `drawing.pdf`。圈号图、工序卡、坐标和首检表单独保存。复跑时选新目录，便于对照两版。`verify` 报告相对于清单新增、删去或改过的文件。

| 手头的资料 | 在总技能目录运行 | 可得到什么 |
|---|---|---|
| 自己的 STEP 单实体 | `python scripts/draw.py part part.stp --out out/part` | 第一角三视、中心剖视候选、未标尺寸的 DXF/PDF、几何证据和工艺建议 |
| 规则轴套及独立设计要求 | `python scripts/draw.py shaft part.step --intent intent.json --out out/shaft` | 对照实体出尺寸和偏差、重开 DXF 复核、导出 A3 图纸 |
| 同一件的两版模型 | `python scripts/draw.py compare old.step new.step` | 对比摘要、包络、体积、圆柱面。先统一坐标系，相同描述量不足以证明几何相同 |
| 改过的 DXF | `python scripts/draw.py audit-dxf revised.dxf --projection out/spindle/projection.json --out out/check` | 针对同版教学件的量取值、界线起点、文字及显示块差异。自有图纸另配[独立要求表](docs/dxf-review.md) |
| 打印 PDF | `python scripts/draw.py inspect revised.pdf --out out/ink` | 在页面上定位压线、叠字候选。扫描件、转曲文字和受限页面需人工复查 |
| 独立读图任务 | `python scripts/draw.py blind revised.pdf --out out/reader` | 中性文件名、读图问题、空白记录和来源摘要。另请独立读者填写，保留先验信息声明 |

## 跟着一个环槽走完全程

[![左侧绿色为本序加工区，橙圈为复测示例。右侧为 B 版首检圈号图摘录。](docs/trace-zh.png)](https://tksbg.github.io/GB-Mechanical-Skills/workbench/balloons.pdf)

在[交互图](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C05)选择下面三个编号。每项都能查到 DXF 图元句柄、形成工序、测量方法和首检记录。

| 图纸要求 | 能确定的几何 | 工艺与检验 |
|---|---|---|
| [C05 · 35±0.05](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C05) | 从右端量到槽右壁。右端面为零，向右为正，名义 Z = −35 mm | OP40 以右端定位，独立复测端面至槽壁 |
| [C06 · 7±0.05](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C06) | 槽左壁名义 Z = −35 − 7 = −42 mm | 用槽宽量具沿周向多点检查，不能靠底径推断 |
| [D05 · Ø44±0.10](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#D05) | 槽底直径。此处 X 采用直径值 | 核实窄测头能否避开两侧槽壁 |

**加工顺序改变了图上应出现的轮廓。** [六道工序](https://tksbg.github.io/GB-Mechanical-Skills/workbench/stages.svg)从来料、粗车制孔、精整基准孔到精车外形、开槽和清理首检。OP30 应保留槽处材料，OP40 才出现槽底。工艺计划核对各控制项何时形成、定位依据何时建立，以及末序是否覆盖全部复检。

**尺寸链能推出 54 mm，图纸上要不要再标一道？** 从凸肩右壁到槽左壁的距离为 `206 − 86 − 24 − 35 − 7 = 54 mm`，独立极限组合为 **53.70～54.30 mm**。计算两壁距离时，先抵消共用的总长与定位项，槽宽仍是 6.95～7.05 mm。派生长度留在[坐标与极限表](https://tksbg.github.io/GB-Mechanical-Skills/workbench/coordinates.csv)，避免引入新的独立闭环。

**20 个圈号为什么有 30 个检验点？** [C14 通用表面要求](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C14)展开为 11 个具体表面，其余 19 个编号各留一行。查看[圈号和测点对应表](https://tksbg.github.io/GB-Mechanical-Skills/workbench/balloons.csv)。空表仍有 30 项待测。模拟读数 35.048 mm 配合扩展不确定度 0.004 mm，上界为 35.052 mm，跨过 35.050 mm。按[这个示例的判定约定](https://tksbg.github.io/GB-Mechanical-Skills/lab.html#inspection)列为不确定。

## 从三维到图纸，程序具体做了什么？

### 1　算投影，再选要表达的视图

[读取实体](gbmech/draw_geometry.py)时检查单位、实体数量、包络、体积、圆柱面及轴向。剖视记录切平面原点、朝向观察者的法向、纸面向右的向量。平面与实体求交得到材料边界，再对保留半边实体做消隐计算，补上切面后方可见的轮廓。核对闭环、孔腔、可见线与虚线后才排剖面线。自由曲线可能被采样为折线，成图仍须复查。[投影原理与限制](docs/projection.md)

布图时把尺寸、引线、详图、技术要求与标题栏的空间都算进去。比较候选视图各自表达了哪些独有特征。检查基本视图方向、中心线对正、详图取区边界和比例、剖切字母与投射方向。小槽确实看不清时才增加详图，并选择足以辨读的倍率。波浪断裂线、通用表面符号放在右下标题栏附近，属于本项目的版式选择。

```sh
python scripts/plan_views.py assets/preflight/proposals.json
python scripts/section_hlr.py scripts/gbmech/sample/spindle.step --origin 0 0 0 --normal 0 -1 0 --right 1 0 0 --out section.json
```

第一条命令比较两份给定方案。`crowded` 有四项问题，`aligned` 通过清单检查。第二条命令分开输出截交、可见边和隐藏边。可跟着[原理教程](https://github.com/TKSBG/DimSift/blob/main/docs/view-planning.md)试改详图倍率。最终纸面效果还要看实际字体、引线和打印结果。

### 2　用设计要求把轴套尺寸连起来

```sh
python assets/shaft/make_step.py out/guide.step
python scripts/draw.py shaft out/guide.step --intent assets/shaft/intent.json --out out/guide
```

[导向套 GA-01](https://tksbg.github.io/GB-Mechanical-Skills/sleeve/review.html)有 5 段外圆和一个直通孔。程序把两端和各台肩按轴向编为 6 个站点。[意图文件](examples/shaft/intent.json)里的 5 条独立长度必须连通所有站点而且没有闭环。加上 5 个外径与 1 个内径，得到 **11 个可编辑尺寸**。

- L04 从右端量 38 mm 到槽右壁，L05 从右壁量 6 mm 到左壁。在输入副本中删掉 L04，槽宽还在，槽位无法唯一确定，程序拒绝这份尺寸方案。
- 沿站点间唯一路径合并带方向的偏差，另一段长度为 `176 − 38 − 30 − 38 − 6 = 64 mm`，独立极限为 63.72～64.28 mm。换版后看 `projection.json` 的 `width_checks`。
- [轴套模式](docs/shaft.md)支持 1～8 段完整同轴外圆、直肩、矩形环槽、实心或等径通孔，模型轴向可为 ±X、±Y、±Z。空心件取纵剖，实心轴取外观主视。偏孔、锥面、圆角、倒角和阶梯内孔需另做表达设计，保留真实结构再走 `part` 或专业 CAD 路径。

### 3　回读图元，核对标注指向了谁

[DXF 回读器](gbmech/dxf_review.py)重开文件，检查定义点、尺寸方向、比例因子 `DIMLFAC`、文字替代和最终显示块。只检查文字会漏掉指向错误，只量距离也会漏掉文字被手改。要求清单必须独立于待测图，否则已删的尺寸很容易从检查范围里一起消失。

<details>
<summary><b>动手试错</b>　把 C05 的两条尺寸界线都向左移 1 mm，数字还能保持 35 吗？</summary>

先运行上面的 `demo`。把下列程序保存成 `shift.py`，放在总技能目录中。它只向新文件写入改动。

```python
from pathlib import Path
import json
import ezdxf

root = Path("out/spindle")
index = json.loads((root / "projection.json").read_text(encoding="utf-8"))
doc = ezdxf.readfile(root / "drawing.dxf")
dim = doc.entitydb[index["annotation_handles"]["C05"][0]]
dim.dxf.defpoint2 = (239, 180)
dim.dxf.defpoint3 = (274, 180)
print(dim.get_measurement())
target = Path("out/shifted.dxf")
if target.exists():
    raise FileExistsError(target)
doc.saveas(target)
```

```sh
python shift.py
python scripts/draw.py audit-dxf out/shifted.dxf --projection out/spindle/projection.json --out out/recheck
```

纸面 X 起点从 240、275 换成 239、274，量取值仍为 35.0。第二条命令预期返回 1。打开 `out/recheck/dxf-review.html` 搜索 C05，可见 `origins` 差异。另有[删定位、改显示块、删中心线等测试](tests/test_dxf_review.py)。

</details>

**几何公差。** 先辨认被控面、轴线或中心平面，再查引线落点、指向、基准次序、直径符号和公差带。DS-002 的通孔圆柱度为 0.01，旁边的 A 单独标识基准。两个轴颈的径向圆跳动才引用 A。公差数值不变时，改变所指对象或将共同带拆开，检验结论都可能不同。[查看实测点算例与算法](docs/tolerance-walkthrough.md)

**表面结构。** 右轴颈的 `Ra 1.6` 左移 12 mm、下移 3 mm 后，尖端依然贴着一条粗实线，却指到了槽底。新加的[符号复验程序](docs/surface-review.md)会计算目标轮廓、文字相对长斜线和横线的位置，并单查 C14 通用要求的括号与占位。它只识别本案例的 SVG 排版。从**源码仓库根目录**运行下面两行可复验六项故意改错，脚本不改原图。

```sh
python skills/mechanical-engineering-drawing/scripts/draw.py demo --out work/spindle
python examples/surface_review.py work/spindle/drawing.svg --challenge
```

**打印图与第三方读图。** [DimSift](https://github.com/TKSBG/DimSift)先找文字与矢量线条可能重叠的区域，再通过局部渲染比较墨迹，区分压到数字和穿过字间空隙。实际 A/B 教学轴从 4 处干涉候选变为 0 处。另给独立读者一份核过隐藏提示的打印图，封存其读数后再看模型。清晰、可解、符合设计意图分别记录。

### 4　为什么接上中望 MCP，仍然可能调用不了机械二级命令？

MCP 客户端只能调用服务已经公开的工具。中望机械版的菜单命令、对象接口和 MCP 的工具名处在不同层。核过的一版通用连接器能管理部分图框、公差框和表面符号，但没有逐一提供局部详图、剖切线和波浪线的专用工具。具体覆盖取决于版本、模块和接口参数。

| 任务 | 中望机械版 2025 中文环境的命令线索 | 需要拿回来的证据 |
|---|---|---|
| 剖切与局部放大 | `ZWMSECTIONLINE`、`ZWMDETAIL` | 实际端点、视向、字母、取区边界和详图关联。曾遇到符号和标签已生成，自动捕捉却带偏剖切线 |
| 圆角与引线 | `ZWMRADIUSDIM`、`ZWMNOTE` | 选中的弧、圆心、真实半径和引线折点。单独的 R 文字无法证明关联正确 |
| 几何公差、基准、粗糙度 | `ZWMFCFRAME`、`ZWMDATUMID`、`ZWMSURFSYM` | 对象类型、框格字段、参数位置、箭头和受控要素 |
| 中心线与波浪断裂 | `ZWMCENTERLINE`、`ZWMWAVILNESSLINE` | 轴线、图层、伸出量、收口和保留轮廓 |

一次水平尺寸调用已经发出，CAD 还在等尺寸线位置。继续发送下一条指令会有被当作答案的风险。实际适配时要跟踪目标文档、当前命令、下一条提示、模态窗口和对象变化，保存重开再查关联。[看完整调用过程与历史证据](https://github.com/TKSBG/zwcad-mechanical-mcp/blob/main/docs/native-commands.md)

同一教学轴有两种交付物。[中望机械版原图 B](examples/spindle/after.pdf)对应的历史 DXF 回读到 10 个尺寸实体、4 个原生表面符号和 3 个公差框。[公开 Skill 重建图](https://tksbg.github.io/GB-Mechanical-Skills/workbench/drawing.dxf)采用 13 个可编辑尺寸及通用图元，数量差异来自表达方式。总 Skill 独立运行，未打包本机中望写图扩展。另一个公开的 [ZWCAD Mechanical MCP](https://github.com/TKSBG/zwcad-mechanical-mcp) 提供只读复核。

### 5　从公差设计到工序、首检

回到总技能目录，按需要单独运行下面的模块。计算示例与表格复核只需要 Python 标准库。

| 要回答的问题 | 模块怎样做 | 证据与入口 |
|---|---|---|
| 公差该收紧在哪一项？ | 带符号的极限叠加、受约束反例、多链分配、离散成本方案比较。孔轴筛选从用户提供的实际极限尺寸开始 | [19 个算例](skills/mechanical-engineering-drawing/references/calculations.md)，含装配位姿、已有仿真响应差分、过程能力与测量区间 |
| 选车削还是多面装夹？ | 按外圆轴线、整周内圆柱、包络和偏置孔区分回转件、带偏置孔回转件、多孔板和复杂件 | [路线建议](docs/routes.md)。材料、毛坯、热处理、夹紧与试切能力需另确认 |
| 翻面后坐标有没有镜像？ | 验证坐标轴的正交性、旋转矩阵行列式和四个不共面见证点。以工序尺寸极限扣除偏心和基准转移损失 | [装夹和余量](skills/mechanical-engineering-drawing/references/methods/machining-review.md)。坐标表不含机床运动指令 |
| 怎样保证工艺卡还对应这版图？ | 核对 STEP、PDF、要求清单的文件摘要，再查工序归属、前置基准、换装坐标、余量与终检覆盖 | [工艺计划字段](docs/process.md) · [输入样例](examples/spindle/plan.json) |
| 实测表是否可信？ | 对照同版报告核对固定列、工件号、仪器与记录。按输入证据区分待测、区间在内、在外或不确定 | [圈号覆盖](docs/balloons.md) · [实测表规则](docs/first-article.md) |

```sh
python scripts/draw.py calc assets/advanced/tolerance_optimizer.json
python scripts/draw.py calc assets/tolerance/parallelism.json
python scripts/allowance.py assets/preflight/allowance-pass.csv
python scripts/setup.py assets/preflight/setup.json
python scripts/draw.py process scripts/gbmech/sample/plan.json --out out/cards
python scripts/draw.py prepare out/cards/process-review.json --out out/form
python scripts/draw.py check out/cards/process-review.json out/form/first-article.csv --out out/blank
```

最后一行有意交回空表，预期返回 1，`pending` 为 30。实测时填副本，保留固定列与原始读数。新件要提供自己的工艺计划、检验点和测量条件。六工序简图和圈号位置受案例约束，不能直接移植。

## 总技能与 13 个独立专题

[下载整包](https://tksbg.github.io/GB-Mechanical-Skills/files/skills.zip)。也可以单独复制下表中的文件夹到智能体技能目录，例如 `~/.codex/skills/`。保留相对目录，遇到同名先比较版本。重新打开会话后可按文件夹名调用。总技能附带 Python 工具。只做专题审查时，可单独取用对应条目。

| 介绍与用法 | 可以这样问 | 单独下载 |
|---|---|---|
| [机械设计工程图 · 总技能](skills/mechanical-engineering-drawing/SKILL.md) | 读取 STEP，出轴套图，检查槽定位，再做工艺与首件复核。 | [ZIP](https://tksbg.github.io/GB-Mechanical-Skills/files/mechanical-engineering-drawing.zip) |
| [从三维模型到首件](skills/gb-mechanical-workflow/SKILL.md) | 用这个轴的 STEP 和 B 版图生成审图、工艺和首检包。 | [ZIP](https://tksbg.github.io/GB-Mechanical-Skills/files/gb-mechanical-workflow.zip) |
| [国标版本检索](skills/gb-reference-search/SKILL.md) | 按发图日查粗糙度表示法，哪些版本仍待实施？ | [ZIP](https://tksbg.github.io/GB-Mechanical-Skills/files/gb-reference-search.zip) |
| [设计与工艺手册查用](skills/gb-handbook-guide/SKILL.md) | 给薄壁轴套选加工和测量资料，列出查表前缺哪些信息。 | [ZIP](https://tksbg.github.io/GB-Mechanical-Skills/files/gb-handbook-guide.zip) |
| [STEP 投影和剖切](skills/gb-step-projection/SKILL.md) | 轴向全剖为什么少了一条槽后缘？按模型复核并重排端视。 | [ZIP](https://tksbg.github.io/GB-Mechanical-Skills/files/gb-step-projection.zip) |
| [尺寸漏标与定位](skills/gb-dimension-audit/SKILL.md) | 槽宽 7 已有，车工能从已标尺寸找出左右槽壁吗？ | [ZIP](https://tksbg.github.io/GB-Mechanical-Skills/files/gb-dimension-audit.zip) |
| [尺寸与几何公差设计](skills/gb-gps-tolerance/SKILL.md) | 给轴颈相对内孔的圆跳动设计检查方法，并说明缺哪些装配输入。 | [ZIP](https://tksbg.github.io/GB-Mechanical-Skills/files/gb-gps-tolerance.zip) |
| [粗糙度与表面结构](skills/gb-surface-texture/SKILL.md) | 按出图日期核对槽底和其余表面的粗糙度表示。 | [ZIP](https://tksbg.github.io/GB-Mechanical-Skills/files/gb-surface-texture.zip) |
| [中望机械版标注回读](skills/gb-zwcad-review/SKILL.md) | 核对本机中望的剖切和半径命令，再检查导出 DXF 的原生对象。 | [ZIP](https://tksbg.github.io/GB-Mechanical-Skills/files/gb-zwcad-review.zip) |
| [毛坯与加工路线](skills/gb-machining-route/SKILL.md) | 为带深孔和窄槽的阶梯轴比较加工路线，输出工序卡及待试切条件。 | [ZIP](https://tksbg.github.io/GB-Mechanical-Skills/files/gb-machining-route.zip) |
| [装夹与工序余量](skills/gb-setup-allowance/SKILL.md) | 给定毛坯范围和最大偏心，判断精车余量是否足够。 | [ZIP](https://tksbg.github.io/GB-Mechanical-Skills/files/gb-setup-allowance.zip) |
| [工件坐标与换装](skills/gb-shop-coordinates/SKILL.md) | 右端面为零，向右为正，列出两道槽壁坐标并与左端复算。 | [ZIP](https://tksbg.github.io/GB-Mechanical-Skills/files/gb-shop-coordinates.zip) |
| [首件检验与判定](skills/gb-first-article/SKILL.md) | 把两端圆跳动和孔圆柱度拆成首件检查项，标明基准和测点。 | [ZIP](https://tksbg.github.io/GB-Mechanical-Skills/files/gb-first-article.zip) |
| [无上下文独立读图](skills/gb-blind-read/SKILL.md) | 只给审图人打印图，先锁定读数，再与设计意图做差异清单。 | [ZIP](https://tksbg.github.io/GB-Mechanical-Skills/files/gb-blind-read.zip) |

## 国标和设计手册怎样参与出图

[全部题录与来源](catalog/README.md)按 15 个专题组织。**2026-12-23 快照**含 146 项 GB/T、7 项 JB/T 和 4 种手册的 12 个分卷或单册。标准中 144 项现行、6 项待实施、3 项已废止。保存旧版是为了复核历史图样。查阅指引和工作方法为原创，未收录付费手册表格或标准全文。具体条款与取值须回到适用版本。

例如审一处表面要求，要分别核对[表示法](https://std.samr.gov.cn/gb/search/gbDetailed?id=d4TgI8ZvHQA%3D&mode=p)、参数定义、测量条件和图样采用日期。遇到新版先看实施日与适用范围。查手册时记录书名、主编、版次、分卷、表号和适用条件。不要把手册推荐值直接写成图样验收限值。

从源码仓库根目录执行，独立包中将 `python -m gbmech search` 换成 `python scripts/draw.py search`。

```sh
python -m gbmech search "GB/T 1182" --kind standard
python -m gbmech search 粗糙度 --date 2026-12-23 --limit 8
python -m gbmech search 成大先 --kind handbook
python -m gbmech search 定位 --kind skill --json
```

离线搜索无需安装第三方库。多词以空格分隔，所有词都要匹配。`--date` 只给时间提示。日期越过快照时重新打开官方详情核验。例见[表面结构专题](skills/gb-surface-texture/SKILL.md)。

**仓库工具与总 Skill 有两个入口。** 上面的 `scripts/draw.py` 在独立技能目录使用。以下命令从源码仓库根目录执行。`python -m gbmech demo --out out/basic` 运行基础投影与工序追溯，打开 `index.html`。需要圈号、PDF 检查和 `review.html` 时请运行总技能的 `demo`。

选装 `python -m pip install ".[mcp]"`，将 MCP 客户端命令设为环境内的 Python，参数为 `["-m","gbmech.mcp"]`。只读工具 `gb_lookup` 支持 `{"query":"粗糙度","kind":"standard"}`，`gb_topic` 支持 `{"skill_id":"gb-step-projection"}`。两者均使用本地数据，不读取 CAD 会话。

## 开发与复验

```sh
python -m unittest discover -s tests -v
python -m pip install -r skills/mechanical-engineering-drawing/scripts/requirements.txt
python tools/sync_master.py --check
python tools/build_site.py site
```

测试按环境跳过未安装的可选依赖。网站构建需要完整出图依赖，目标目录须为新目录。更新题录后运行 `python tools/index_skills.py`，再执行 `python tools/sync_master.py` 刷新独立包。欢迎用合成模型和可核验的官方链接补充案例。勿上传涉密图样。

[DimSift 图面审查](https://github.com/TKSBG/DimSift) · [中望机械版 DXF 回读](https://github.com/TKSBG/zwcad-mechanical-mcp) · [EngGate 管理 Windows MCP 后端](https://github.com/TKSBG/EngGate)

[Apache-2.0](LICENSE) · [示例来源](NOTICE) · 独立开源项目。教学资料不得用于生产放行。
