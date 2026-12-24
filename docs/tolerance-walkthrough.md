# 两个支承面各只差 0.01 mm，为什么会超出 0.02 mm 公差？

[English](#english) · [总技能](../skills/mechanical-engineering-drawing/SKILL.md) · [全部计算示例](../skills/mechanical-engineering-drawing/references/calculations.md) · [回到项目](../README.md)

一块刚性盖板跨在左右两个支承面上。检验员分别量了两面，各自的最高点与最低点都只差 0.01 mm。设计要求两个面共同落入一对平行于基准 A、间距 0.02 mm 的平面内。把两组读数放回同一高度坐标，结果就变了。

```text
高度 z / mm      左支承      右支承      两面一起看
  0.040                       ● ●       ┐ 最高
  0.030                        ●        │
  0.020           ●                     │ 跨度 0.030
  0.010          ● ●                    ┘ 最低
             ──────────────────────────   基准 A 的方向
```

**每面单独需要 0.010 mm，共同覆盖需要 0.030 mm，超出 0.010 mm。** 如果量完左面后给右面单独调零，就丢掉了装配关心的高度差。下面用可运行的反例，从功能、标注、尺寸分配一直查到测量记录。

## 如何复现

在仓库根目录进入下列文件夹。已经解压独立总技能的读者直接在含 `SKILL.md` 的目录运行后续命令。只跑 `calc` 需要 Python 标准库，推荐 Python 3.12。

```sh
cd skills/mechanical-engineering-drawing
```

各节为独立教学算例。除另注外，长度都是 mm，数值来自随包 JSON。`calc` 返回码 0 表示完成计算。读取 `result` 下的数值、`review`、`errors` 或 `status` 判断发现了什么。输出保留 `release: false`。示意图只说明几何关系，正式符号、适用规则和判定依据需按合同、发图日和[标准题录](../catalog/README.md)回查。

## 1　先确定被控要素，再看框格

先写一句可验证的失效描述。例如“销能穿过入口却在出口卡住”，需要看整个配合长度内的相对位置。只在入口量孔径，无法得到这项信息。

| 功能问题 | 该追到哪一处 | 用什么几何关系解释 |
|---|---|---|
| 一个支承面自身是否翘曲 | 该表面及受控范围 | 平面度看一对可自由调整方向的平行平面，不引入外部基准 |
| 支承面相对底座是否倾斜 | 被控面，以及用于建立方向的基准 A | 面平行度限定两平面方向平行于 A，允许公差带整体沿法向移动 |
| 两块支承是否要共同承托同一盖板 | 两个面是否都在同一要求的作用范围内 | 本例用共同带，两个面共用一对边界平面 |
| 定位孔的中心要素是否偏离理论位置 | 与孔尺寸关联的中心要素、理论正确位置及基准顺序 | 本例用位置度，理论轴线固定，圆柱公差带按直径给值 |

**把引线沿箭头追到终点。** 先确认引线指向的是哪个视图、哪一面、哪条尺寸线及哪段长度。表面要求需能唯一关联受控面。轴线要求需核对指引与孔或轴尺寸的关联，避免误读成孔壁局部要求。再沿实际测量方向确认参照面、轴线和公差带。引线画在纸面上的折转角不能单独证明测量方向。`calc` 接收已核实的字段和数据，无法替你认出 CAD 图上的箭头落点。

以 [DS-002/B 原图](../examples/spindle/after.pdf) 为例，按下图的编号关系核对[投影和标注源码](../gbmech/draw_spindle.py)。

[![空心阶梯轴工程图与控制项索引](case.png)](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C08)

- [C07](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C07) 控制通孔尺寸 24.00～24.02。[C08](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C08) 处的圆柱度 0.01 控制孔面自身。旁边的 A 把通孔标为基准要素，用它建立后续要求的基准轴线。不能把 A 填入圆柱度的引用栏。
- [C09](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C09) 和 [C10](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C10) 分别控制左右轴颈对 A 的径向圆跳动 0.02。逐截面转一周取示值极差，不能把多个截面的所有读数合并成一次全跳动结果。
- [独立读图记录](review.md)中，读者找到了尚未量化的孔端测头避让长度。圆柱度、跳动和有效扫描范围仍需专门评定。下面的孔位与平面算法不能代替这些检查。

## 2　基准次序与孔轴位置是两道检查

```sh
python scripts/draw.py calc assets/advanced/datum_designer.json
python scripts/draw.py calc assets/tolerance/gdt.json
python scripts/draw.py calc assets/advanced/gdt_designer.json
```

**第一道，坐标系怎样建立。** 这是另一个平面定位例。A 为底面三点支承，B 为侧面两点导向，C 为端面一点止挡。刚体发生微小平移 `v` 和转动 `ω` 时，接触点 `r` 沿法向 `n` 的位移为 `n·v + (r×n)·ω`。逐个加入约束行 `[n, r×n]`，看矩阵的秩增加多少，便知道新接触消除了几种独立运动。

| 接触 | 该例新增约束 | 累计秩 | 剩余自由度 |
|---|---|---:|---:|
| A，法向 Z | Z 平移、绕 X 与 Y 转动 | 3 | 3 |
| B，法向 Y | Y 平移、绕 Z 转动 | 5 | 1 |
| C，法向 X | X 平移 | 6 | 0 |

这个模型假设刚体、无摩擦、接触持续。即使互换 B、C 后最终秩仍为 6，实际基准建立的优先级也可能改变。秩仅回答约束是否独立。功能基准、实际基准模拟、夹紧稳定性各自需要证据。

**第二道，读出的框格是否表达了设计意图。** 在 `gdt.json` 中，设计输入是 A → B → C，图面记录是 A → C → B，且 `diameter=false`。输出同时列出 `datum_order_mismatch` 和 `diameter_symbol_missing`。程序还能按预期圆柱模型试算直径 0.113137，大于给定 0.10。此时优先处理解释冲突，确认坐标按正确基准建立后再评定零件。`expected_datums` 要来自装配功能或已批准方案，直接复制图面顺序无法发现抄错。

**换用标注语义一致的 `gdt_designer.json`。** 该例给出 `locate_axis`、`position`、Ø0.060 和 A → B → C。沿理论轴线，截面偏差以 `[dx, dy, z]` 记录。Ø 限制整个圆柱带直径，单边可用半径是 0.030。固定理论轴线下，覆盖样点所需的最小直径为 `2 × max √(dx² + dy²)`。不能先把样点重新居中。

| 截面 z | dx | dy | 径向偏移 | 所需直径 |
|---:|---:|---:|---:|---:|
| 0 | 0.010 | 0.008 | 0.012806 | 0.025612 |
| 18 | 0.030 | 0.012 | 0.032311 | 0.064622 |

入口落入带内，出口超出。实际输出 `sample_zone_width = 0.0646219777`，`margin = −0.0046219777`，`status = conflict`。这里的负余量按**直径**表示。两个截面足以给出反例，未超限的少量样点无法证明全长都满足。中心要素提取、基准拟合、材料要求与测量不确定度仍需另核。

## 3　独立公差带与共同公差带

```sh
python scripts/draw.py calc assets/tolerance/parallelism.json
python scripts/draw.py calc assets/tolerance/flatness.json
```

第一条复现开头的两组读数。沿同一基准法向，分别取每面的最大值减最小值，得到 `individual = [0.01, 0.01]`。两面合并后取极差，得到 `combined = 0.03`。两个独立带各有自己的高度自由度，共同带只有一个。这里的“逐面”指两个面分别评定，不能与“在一个面内限定局部区域”的要求混用。均值之差也不能代替共同带宽度。平行度本身不限定支承到基面的绝对高度，需要时另给高度尺寸和偏差。

把下面内容另存为 `pads.json`。`function` 来自设计意图，`common` 来自实际读图。故意让两者冲突，观察程序怎样把标注问题与样点问题分开。

```json
{
  "tool": "gdt_designer",
  "data": {
    "controls": [{
      "id": "pads",
      "function": "common_seat",
      "kind": "parallelism",
      "datums": ["A"],
      "expected_datums": ["A"],
      "common": false,
      "tolerance": 0.02,
      "surfaces": [[0.01, 0.02, 0.01], [0.04, 0.03, 0.04]]
    }]
  }
}
```

```sh
python scripts/draw.py calc pads.json
```

| 修改 `function` / `common` 后复算 | 采用带宽 | 余量 | 结果 |
|---|---:|---:|---|
| `common_seat` / `false` | 0.030 | −0.010 | 两项冲突，图面单独标注与共同承托意图不符，样点也超限 |
| `common_seat` / `true` | 0.030 | −0.010 | 标注冲突解除，样点问题仍在 |
| `seat` / `false` | 0.010 | +0.010 | 独立承托时为 `candidate`。这已更改功能假设，不能据此放行原方案 |

第二条自带的平面度算例没有基准。程序在四个空间点上搜索最窄平行平面带，允许方向改变。固定 Z 高差是 0.030，自由取向的结果约 0.015，依然超过 0.010。点云覆盖、探测方向和滤波方案需另核。

## 4　孔比轴大，装配还能卡住吗？

```sh
python scripts/draw.py calc assets/advanced/fit_selector.json
python scripts/draw.py calc assets/advanced/assembly_variation.json
```

[孔轴配合样例](../skills/mechanical-engineering-drawing/assets/advanced/fit_selector.json)另给了 0.010 的位置度直径预算、0.003 的其他径向损失和 0.006 的最小单边工作净隙。先计算最小直径间隙 `Dmin − dmax`，再算 `单边净隙 = (Dmin − dmax − 0.010) / 2 − 0.003`。已按径向给出的损失只扣一次。最松端按理想尺寸的 `(Dmax − dmin) / 2` 与 0.034 比较。

| 零起算候选 | 孔极限 | 轴极限 | 最小直径间隙 | 扣损后的单边净隙 | 最松端 |
|---:|---|---|---:|---:|---:|
| 0 | 18.000～18.018 | 17.960～17.970 | 0.030 | 0.007 | 0.029 |
| 1 | 18.000～18.018 | 17.980～17.990 | 0.010 | −0.003 | 0.019 |
| 2 | 18.005～18.020 | 17.960～17.970 | 0.035 | 0.0095 | 0.030 |
| 3 | 18.005～18.020 | 17.980～17.990 | 0.015 | −0.0005 | 0.020 |

四项名义配合类别都是间隙配合，满足预算的只有 `feasible_indices = [0, 2]`。反算候选 0 的位置度直径预算上限为 `0.030 − 2 × (0.006 + 0.003) = 0.012`。这只是给定误差模型的上限。先确认配合件的偏移、温度与变形是否已计入，再选图面值。程序按给出的极限筛选，基本尺寸仅作记录，无配合代号查表。

第二条另用 Ø12 孔和 Ø11.90 杆检验两个工位。两杆必须共享同一刚体位姿。扣掉径向损失和工作净隙后，每站容许的偏心是 `0.05 − 0.004 − 0.003 = 0.043`。在 0° 时同时平移 X = −0.040 可行，最小余量为 0.023。转至 0.15° 后没有找到共同平移解。程序只检查输入的转角，示例允许自由平移，孔底和环肩也未给定，因此状态为 `review`。

## 5　共用尺寸影响两条链，公差该收在哪一项？

```sh
python scripts/draw.py calc assets/advanced/tolerance_stack.json
python scripts/draw.py calc assets/advanced/tolerance_allocator.json
python scripts/draw.py calc assets/advanced/tolerance_optimizer.json
python scripts/draw.py calc assets/tolerance/witness.json
```

给定槽腔宽度 `W = 30±0.05`、嵌件 `I = 22±0.02`、垫片 `S = 7.90±0.05`。第一条按可独立取极限的线性模型计算。求最小时，正项取下限，负项取上限。求最大时反过来。

| 功能量 | 目标 | 独立取限 | 最坏情况 |
|---|---|---|---|
| 轴向间隙 `W − I − S` | 0.02～0.18 | −0.02～0.22 | `29.95 − 22.02 − 7.95 = −0.02`，可能干涉 |
| 台阶尺寸 `W − I` | 7.94～8.06 | 7.93～8.07 | 两端各越界 0.01，单改垫片无效 |

**连续分配。** 固定嵌件，留下的间隙半宽预算为 `0.08 − 0.02 = 0.06`。`tolerance_allocator` 从工艺下限出发，按剩余可扩宽度加权分配，碰到约束的参与项停止扩带，并按 0.001 网格向内取整。本例 W 与 S 各取 ±0.03。间隙变成 0.02～0.18，台阶为 7.95～8.05。间隙两端的额外储备都为零。

**离散成本。** 若 W 和 S 各自只有 ±0.05、±0.04、±0.02 三档，`tolerance_optimizer` 枚举 9 种组合，先同时核查两条链，再对 3 种可行组合比较输入成本。被两条链同时否决的组合只算一个。

| W 偏差 | S 偏差 | 教学成本分 | 最小储备 |
|---:|---:|---:|---:|
| ±0.04 | ±0.02 | 7 | 0 |
| ±0.02 | ±0.04 | 7 | 0 |
| ±0.02 | ±0.02 | 9 | 0.02 |

两项最低分方案并列，都没有最坏情形储备。是否付出额外成本要看工艺能力、测量条件和风险。分值由算例提供，不代表供应商报价。

**有证据支持的耦合约束。** `witness.json` 单独演示一个更强的条件，规定 `W − I` 必须落在 7.98～8.02，且原单项尺寸仍须满足。程序枚举可行域顶点，给出实现最小值的组合 `29.96 − 21.98 − 7.95 = 0.03` 和最大值的组合 `30.04 − 22.02 − 7.85 = 0.17`。只有实际配选或工艺确实保证了这项附加条件，才能据此缩窄预测范围。

## 6　从图面限值回到实测记录

```sh
python scripts/draw.py calc assets/tolerance/measurement.json
python scripts/draw.py calc assets/advanced/process_capability.json
```

测量例约定用 `[y − U, y + U]` 和闭合规格区间比较。规格是 9.980～10.020，扩展不确定度 U 为 0.005。区间完全落入时记 `inside`，完全分离时记 `outside`，跨界时记 `undecided`。因此 9.980 这个读数需要复核，10.015 的上端恰好等于限值，10.026 的下端已超限。四个样本合计 2 个在内、1 个在外、1 个待判。

过程能力例用另一批 8 个模拟读数，规格 17.950～18.050，U 为 0.003。读数 18.049 的上端达到 18.052，故待判。整组均值 18.00975，样本标准差约 0.018266。按较近规格边界计算 `min(USL − 均值, 均值 − LSL) / (3s) ≈ 0.735`。程序使用整组样本标准差，稳定性、独立性和分布均未确认，`status = review`。不能据此承诺量产能力。

[首件表](first-article.md)还查工件号、版次、量具、校准与数据来源。以 C05 的 35±0.05 为例，模拟读数 35.048、U = 0.004 得到 35.044～35.052，跨越上限。证据齐全时记 `uncertain`，缺量具号则记 `pending` 并单列区间关系。测量规则须经项目确认，所有样例均不签发加工或验收结论。

## English

### Why two pads with 0.010 mm variation each can exceed a 0.020 mm tolerance

A rigid cover rests on two pads. Each pad has a measured height range of 0.010 mm. The cover needs both pads to fit between **one pair** of planes parallel to datum A, 0.020 mm apart. The drawing and the inspection setup must preserve that distinction.

Working from the repository, run `cd skills/mechanical-engineering-drawing`. With the standalone ZIP, start in the folder containing `SKILL.md`. The calculations below require only the Python standard library. The examples are separate synthetic cases in millimetres. A zero exit code for `calc` means the calculation ran. Check `result` for conflicts and open questions. All examples retain `release: false`.

### 1. Identify the feature and the function

Follow the leader all the way to its attachment. Identify the view, surface or feature of size, controlled length, theoretically exact location, references and direction of evaluation. A leader's bend on the page cannot establish the measurement direction. The calculation takes interpreted fields as input. A reviewer must confirm those fields against the drawing.

| Functional question | Model used here |
|---|---|
| Is a single support face warped? | Flatness, two freely oriented parallel planes, no datum |
| Does a face tilt relative to the base? | Surface parallelism, two planes parallel to A, free to translate together along the normal |
| Can two pads support one cover? | A common pair of planes containing both sets of samples |
| Will the locating pin align through the full engagement length? | Position of the derived centre feature in a fixed cylindrical zone |

On the [original DS-002/B drawing](../examples/spindle/after.pdf), C07 controls bore size, 24.00–24.02. C08 controls the bore's own cylindricity, 0.01. The nearby datum feature symbol A identifies the bore used to establish the reference axis for C09 and C10. Each journal has a radial circular runout requirement of 0.02 relative to A. Read the indicator range over one revolution at each section separately. Pooling extrema across all sections changes the evaluation. The [independent readback](review.md) flagged missing probe clearance near the bore ends. These checks require separate inspection methods beyond the position and plane calculations below.

### 2. Check the datum sequence and the position zone separately

```sh
python scripts/draw.py calc assets/advanced/datum_designer.json
python scripts/draw.py calc assets/tolerance/gdt.json
python scripts/draw.py calc assets/advanced/gdt_designer.json
```

The first example uses a planar fixture. For a point at `r` with normal `n`, the small-displacement constraint row is `[n, r×n]`. Three support points on A remove translation along Z and rotations about X and Y. Two guide points on B remove translation along Y and rotation about Z. Stop C removes translation along X. The cumulative rank goes 3 → 5 → 6. This assumes rigid bodies and sustained frictionless contact. Full rank alone cannot confirm datum precedence, reproducibility or clamping stability.

The second file records A → C → B against an independently specified A → B → C. It also omits the diameter symbol for the intended cylindrical zone. The result includes both `datum_order_mismatch` and `diameter_symbol_missing`. The trial diameter is 0.113137 against 0.100. Resolve the drawing and alignment discrepancies before judging the part.

The third file specifies Ø0.060 in A → B → C. The axis errors `[dx, dy, z]` are `[0.010, 0.008, 0]` and `[0.030, 0.012, 18]`. With the theoretical axis fixed, the required diameter is `2 × max √(dx² + dy²)`. The first station requires 0.025612 and the second 0.064622. The result reports `sample_zone_width = 0.0646219777` and `margin = −0.0046219777` on diameter. The second station disproves containment. A few samples inside the zone cannot prove full-length conformity. Datum fitting, axis extraction, material requirements and measurement uncertainty need independent assessment.

### 3. Compare independent and common zones

```sh
python scripts/draw.py calc assets/tolerance/parallelism.json
python scripts/draw.py calc assets/tolerance/flatness.json
```

The first file uses heights from a single reference, [0.010, 0.020, 0.010] and [0.040, 0.030, 0.040]. Independent bands can translate separately. A common band must span 0.040 − 0.010 = 0.030. Resetting the instrument on each pad loses the relative offset. Independent assessment of two faces also differs from specifying a restricted local area on one face. Absolute seat height needs a separate dimensional requirement.

Save the `pads.json` block in section 3 above and run `python scripts/draw.py calc pads.json`. Change the two fields below to reproduce the three results. `function` records design intent. `common` records what the drawing actually says.

| `function` | `common` | Width | Finding |
|---|---|---:|---|
| `common_seat` | `false` | 0.030 | Drawing and intent disagree. Samples also exceed the limit. |
| `common_seat` | `true` | 0.030 | The notation now matches the intent. The sample conflict remains. |
| `seat` | `false` | 0.010 | Candidate under a different functional assumption. |

For flatness, the second file lets the bounding planes rotate. The fixed Z range of the four points is 0.030. The narrowest slab for the sampled points is about 0.015, still above 0.010.

### 4. Budget clearance and test a shared assembly pose

```sh
python scripts/draw.py calc assets/advanced/fit_selector.json
python scripts/draw.py calc assets/advanced/assembly_variation.json
```

For the first hole and shaft pair, minimum diametral clearance is 18.000 − 17.970 = 0.030. After a position diameter budget of 0.010 and another radial loss of 0.003, the net one-sided gap is `(0.030 − 0.010) / 2 − 0.003 = 0.007`. The required gap is 0.006. The corresponding upper budget for position diameter is 0.012. At the loose end the ideal radial clearance is 0.029 against a cap of 0.034. All four pairs have positive diametral clearance, yet only indices 0 and 2 meet both requirements. Supply verified size limits directly. The tool performs no fit-code lookup.

The second example tests two rods in a single rigid pose. The permissible eccentricity per station is 0.043. At zero yaw, translating both rods by −0.040 along X gives a minimum margin of 0.023. At 0.15° no common translation works. The example tests only the stated angles and allows unrestricted translation. It leaves bore bottoms and shoulders unchecked, hence `review`.

### 5. Compare two tolerance chains and three manufacturing choices

```sh
python scripts/draw.py calc assets/advanced/tolerance_stack.json
python scripts/draw.py calc assets/advanced/tolerance_allocator.json
python scripts/draw.py calc assets/advanced/tolerance_optimizer.json
python scripts/draw.py calc assets/tolerance/witness.json
```

Let width W = 30±0.05, insert I = 22±0.02 and shim S = 7.90±0.05. Minimize each linear expression by taking lower limits for positive terms and upper limits for negative terms. Reverse those choices for the maximum.

| Chain | Required limits | Independent extremes |
|---|---|---|
| Axial gap W − I − S | 0.02 to 0.18 | −0.02 to 0.22 |
| Housing step W − I | 7.94 to 8.06 | 7.93 to 8.07 |

Tightening S alone cannot fix the housing step. Holding I fixed, the allocator distributes available width from manufacturing floors, freezes terms as constraints bind and rounds inward on a 0.001 grid. With W and S both at ±0.03, the gap just meets both limits and the step spans 7.95–8.05.

For three available bands each, the optimizer checks nine combinations against both chains. Three remain. W and S at ±0.04 and ±0.02 in either order cost seven synthetic points with zero minimum margin. Both at ±0.02 cost nine points and retain 0.02 margin. The scores come from the input. Use actual process evidence and supplier costs for a decision.

The last file imposes a separate, tighter joint constraint of 7.98–8.02 on W − I. Feasible vertices give the extremes 29.96 − 21.98 − 7.95 = 0.03 and 30.04 − 22.02 − 7.85 = 0.17. Rely on the narrower range only if the process or a verified matching procedure enforces the extra constraint.

### 6. Check measurement uncertainty and evidence

```sh
python scripts/draw.py calc assets/tolerance/measurement.json
python scripts/draw.py calc assets/advanced/process_capability.json
```

The first example compares each interval `[y − U, y + U]` to closed limits of 9.980–10.020 with U = 0.005. A reading of 9.980 straddles the lower limit. The upper endpoint for 10.015 equals the upper limit. The lower endpoint for 10.026 exceeds it. The four readings give two `inside`, one `outside` and one `undecided`.

A separate process study uses eight simulated observations, limits of 17.950–18.050 and U = 0.003. The upper endpoint for 18.049 reaches 18.052. The sample mean is 18.00975, the overall sample standard deviation is about 0.018266 and the distance to the nearer limit divided by three sample standard deviations is about 0.735. Stability, independence and distribution are unconfirmed. The status stays `review`.

The [first-article worksheet](first-article.md) also checks traceability. A simulated C05 reading of 35.048 with U = 0.004 spans 35.044–35.052 across the 35.050 upper limit. Complete evidence yields `uncertain`. A missing instrument ID leaves the row `pending` and retains the interval result separately. Agree on the decision rule before use. These examples never authorize production or acceptance.

## 复核源码 / Inspect the implementation

[工具分派 / Dispatch](../skills/mechanical-engineering-drawing/scripts/analysis_tools.py) · [基准、几何与装配 / Geometry](../skills/mechanical-engineering-drawing/scripts/geometry_tools.py) · [多链与成本 / Chains](../skills/mechanical-engineering-drawing/scripts/chain_tools.py) · [基础几何计算 / Sample geometry](../skills/mechanical-engineering-drawing/scripts/dimsift/tolerance/_geometry.py) · [回归案例 / Regression cases](../tests/test_advanced.py)
