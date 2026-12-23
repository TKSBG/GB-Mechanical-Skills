# GB Mechanical Skills · 机械设计工程图

[**下载总 Skill**](https://github.com/TKSBG/GB-Mechanical-Skills/releases/latest/download/mechanical-engineering-drawing.zip) · [阶梯轴审查报告](https://tksbg.github.io/GB-Mechanical-Skills/workbench/review.html) · [导向套尺寸图](https://tksbg.github.io/GB-Mechanical-Skills/sleeve/review.html) · [首检圈号图](https://tksbg.github.io/GB-Mechanical-Skills/workbench/balloons.pdf)

一个文件夹带齐 13 个专题的出图方法、标准和手册索引、计算程序与两套实物几何案例。无需安装 CAD 或 MCP。输入 STEP，查看投影、核对尺寸和公差，追到工序与首检记录。

**把槽宽标出来，车工就知道槽开在哪里了吗？** 打开轴的剖视图，点选 35 和 7 两个尺寸，沿着每个标注找到负责工序、测量方法和首检记录。

[**在线查国标、手册和技能**](https://tksbg.github.io/GB-Mechanical-Skills/) · [**交互读图**](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C05) · [下载安装包](https://github.com/TKSBG/GB-Mechanical-Skills/releases/latest) · [English](README.en.md)

[![点击图上标注，查看槽定位尺寸对应的加工工序和首检要求](docs/case.png)](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C05)

## 只装一个 Skill

将 [mechanical-engineering-drawing](skills/mechanical-engineering-drawing/SKILL.md) 整个文件夹放入智能体的技能目录，例如 `~/.codex/skills/`。重开会话可用 `$mechanical-engineering-drawing`。也可以直接进入解压后的文件夹，在 Python 3.12 虚拟环境中执行。

```sh
python -m pip install -r scripts/requirements.txt
python scripts/draw.py demo --out out/spindle
python scripts/draw.py verify out/spindle
```

打开 `out/spindle/review.html`。先看 [DXF 回读](docs/dxf-review.md) 与 PDF 图面检查，再对照[工艺](docs/process.md)、[圈号](docs/balloons.md)和[实测表](docs/first-article.md)。另有 [19 个可运行算例](skills/mechanical-engineering-drawing/references/calculations.md)，覆盖尺寸链、配合、几何公差、装配与过程能力。检索和数值计算只需 Python 标准库。

### 换一根带槽导向套

[GA-01 模型](https://tksbg.github.io/GB-Mechanical-Skills/guide.step)含五段外圆和一个直通孔。[设计输入](examples/shaft/intent.json)独立给出 11 项控制。试着删掉 L04，槽宽仍在，程序会拒绝缺少轴向定位依据的方案。

```sh
python assets/shaft/make_step.py out/guide.step
python scripts/draw.py shaft out/guide.step --intent assets/shaft/intent.json --out out/guide
python scripts/draw.py part out/guide.step --out out/projection
```

[轴套模式](docs/shaft.md)支持 1～8 段同轴圆柱和可选等径通孔。`part` 模式为其他单件生成未标尺寸的投影草案。倒角、圆角、偏孔等复杂特征和功能公差须独立设计。自动结果供复核，不可直接投产。

## 先看一根空心阶梯轴

[旋转三维模型](https://tksbg.github.io/DimSift/?lang=zh#spindle/model) → [中望机械版 A3 原图](examples/spindle/after.pdf) → [从 STEP 重建的 DXF](https://tksbg.github.io/GB-Mechanical-Skills/case/drawing.dxf) → [六道工序状态](https://tksbg.github.io/GB-Mechanical-Skills/case/stages.svg) → [工艺与首检卡](https://tksbg.github.io/GB-Mechanical-Skills/case/process.html)

| 追踪什么 | 去哪里看 | 复核结果 |
|---|---|---|
| 槽在哪里 | [C05](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C05) 和 [C06](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C06) | 右端面到右壁 35±0.05，槽宽 7±0.05。右端为零、向右为正时两壁为 −42、−35 mm |
| 右台阶有多长 | [改动公差试算](https://tksbg.github.io/DimSift/tolerance.html?lang=zh#spindle) | 206 − 86 − 24 − 7 − 35 = 54 mm。独立取限为 53.70～54.30 mm |
| 槽何时形成 | [工序路线](https://tksbg.github.io/GB-Mechanical-Skills/case/operations.csv) | OP30 留实体，OP40 从右端定位开槽，OP50 独立复检 |
| 通用粗糙度如何核验 | [C14](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C14) | 展开为 11 个表面。整件 20 项要求对应 30 个首检记录位，实测留空 |

[独立读图与限制](docs/review.md) · [投影方法](docs/projection.md) · [工艺路线推断](docs/routes.md) · [卡片输入与审查](docs/process.md)

## 一次跑完整案例

使用 Python 3.12 虚拟环境，在源码根目录执行。安装几何依赖后可离线运行。

```sh
python -m pip install ".[drawing]"
python -m gbmech demo --out out/spindle
```

打开 `out/spindle/index.html`。程序读取[真实 STEP](examples/spindle/spindle.step)并计算剖切和消隐，生成带 13 个可编辑尺寸的 DXF、SVG 和几何证据。依据[受控教学输入](examples/spindle/workshop.json)与[显式工艺计划](examples/spindle/plan.json)生成工序图、卡片、坐标、余量表和首检记录。最后核对 20 个特性编号的图元句柄、工序归属和检验覆盖。换输出目录可保留旧版结果。

**换自己的零件**　运行 `python -m gbmech part part.step --out out/new-part`。单实体先出未标注视图与候选工艺。程序按圆柱面轴线和包络区分轴套、带偏置孔的回转件、多孔板和须人工分解的零件。看过功能要求和工艺条件后，按[计划字段](docs/process.md)组织独立输入，再用 `python -m gbmech process plan.json --out out/cards` 出表。示例专用标注和六阶段示意有几何限制。不要套用示例的材料、尺寸或公差。

**中望机械版**　原图供对照。自动重建的 DXF 使用通用图元，曲线可能离散化。原生 DWG 标注须在相应 CAD 环境建立、回读并打印复核。可另用[中望只读 MCP](https://github.com/TKSBG/zwcad-mechanical-mcp) 和 [DimSift](https://github.com/TKSBG/DimSift) 查 DXF 与 PDF。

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

## 在网页、终端或 MCP 查资料

[全部题录与来源](catalog/README.md)按 15 个专题组织。**2026-12-23 快照**含 146 项 GB/T、7 项 JB/T 和 4 种手册的 12 个分卷或单册。标准中 144 项现行、6 项待实施、3 项已废止。保存旧版是为了复核历史图样。查阅指引和工作方法为原创，未收录付费手册表格或标准全文。具体条款与取值须回到适用版本。

```sh
python -m gbmech search "GB/T 1182" --kind standard
python -m gbmech search 粗糙度 --date 2026-12-23 --limit 8
python -m gbmech search 成大先 --kind handbook
python -m gbmech search 定位 --kind skill --json
```

离线搜索无需安装第三方库。多词以空格分隔，所有词都要匹配。`--date` 只给时间提示。日期越过快照时重新打开官方详情核验。例见[表面结构专题](skills/gb-surface-texture/SKILL.md)。

选装 `python -m pip install ".[mcp]"`，将 MCP 客户端命令设为环境内的 Python，参数为 `["-m","gbmech.mcp"]`。只读工具 `gb_lookup` 支持 `{"query":"粗糙度","kind":"standard"}`，`gb_topic` 支持 `{"skill_id":"gb-step-projection"}`。两者均使用本地数据，不读取 CAD 会话。

## 复验

```sh
python -m unittest discover -s tests -v
python -m pip install -r skills/mechanical-engineering-drawing/scripts/requirements.txt
python tools/sync_master.py --check
python tools/build_site.py site
```

测试按环境跳过未安装的可选依赖。网站构建需要完整出图依赖，目标目录须为新目录。更新题录后运行 `python tools/index_skills.py`，再执行 `python tools/sync_master.py` 刷新独立包。欢迎用合成模型和可核验的官方链接补充案例。勿上传涉密图样。

[Apache-2.0](LICENSE) · [示例来源](NOTICE) · 独立开源项目。教学资料不得用于生产放行。
