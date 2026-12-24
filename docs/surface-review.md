# Ra 写对了，符号落在哪个面上？

[English](#surface-callout-readback) · [示例程序](../examples/surface_review.py) · [图纸生成代码](../gbmech/draw_spindle.py) · [设计要求](../examples/spindle/workshop.json)

**把右轴颈的 Ra 1.6 整体左移 12 mm、下移 3 mm。** 符号尖端仍压着一条粗实线，数字也完全正确，但那条线属于槽底。只做文字检索、检查符号有没有碰到任意一条线或检查压线，都容易漏掉这个错误。

## 运行与复验

从仓库根目录运行。已有 DS-002/B 总技能输出时，只运行第三行并替换文件路径。检查脚本只需 Python 标准库。

```sh
python -m pip install -r skills/mechanical-engineering-drawing/scripts/requirements.txt
python skills/mechanical-engineering-drawing/scripts/draw.py demo --out work/spindle
python examples/surface_review.py work/spindle/drawing.svg --challenge
```

输入是总技能按 STEP 重建的 `drawing.svg`。原生中望对照图 `after.pdf`、圈号图、其他零件和经过重新排版的 SVG 均超出范围。脚本只读原图，打印 SHA-256。省略 `--challenge` 只查当前图。退出码 0 表示选定检查匹配且所选挑战全部检出，1 表示发现差异或漏检，2 表示输入或格式错误。

## 如何把符号和表面对应起来

1. **先确定目标面。** 固定案例使用 420 × 297 mm 图纸，SVG 原点在纸面左上，X 向右、Y 向下，轴线在 Y = 142。直孔下母线为 142 + 24/2 = 154。左右轴颈上母线分别是 142 − 48/2 = 118 和 142 − 50/2 = 117。程序从图中回读对应的 0.50 mm 实线，确认整段坐标存在，再核对尖端是否落在这一段内部。0.01 mm 是这里的图面接触比较阈值。
2. **再检查符号形状和读向。** 取折线最低尖端、长斜线顶端和横线终点。检查长横线是否向右、去除材料用的短横线是否相接。读取 Ra 的文字锚点，在该高度按长斜线两端线性插值，比较文字是否在斜线右侧且位于长横线下方。以 C12 为例，长横线在 Y = 107，文字中心在 109.8，向下相差 2.8 mm。
3. **单独处理通用要求。** C14 表示其余适用表面。它带括号和基本图形符号，放在右下标题栏上方，故不要求尖端接触零件。脚本检查本版指定区域、标题栏上边线和括号相对位置。这个放置区域是该教学图的版式约定。

| 编号 | 要求 | 目标区间，纸面 mm | 原图尖端 (X, Y) |
|---|---|---|---|
| C11 | 直孔 Ra 1.6 | X = 69～275，Y = 154 | (183, 154) |
| C12 | 左轴颈 Ra 1.6 | X = 69～109，Y = 118 | (81, 118) |
| C13 | 右轴颈 Ra 1.6 | X = 240～275，Y = 117 | (247, 117) |
| C14 | 其余 Ra 3.2 | 右下，标题栏顶线 Y = 247 上方 | (364, 243) |

Ra 数值单位为 μm。图面坐标和比较阈值不能作为零件尺寸或加工公差。

## 六个反例

程序先核对基线，再从同一基线分别复制六份内存树，每次只引入一类问题。以下是实际检出的原因。

| 独立改动 | 输出 |
|---|---|
| C12 整组上移 1 mm，尖端悬空 | `C12 surface contact` |
| C13 整组移至 (235, 120)，落到槽底 | `C13 surface contact` |
| C11 文字上移 4 mm，越过横线 | `C11 under long bar` |
| C12 文字左移 10 mm，越过长斜线 | `C12 right of long leg` |
| C13 数值改成 Ra 3.2 | `C13 Ra value` |
| C14 整组下移 7 mm，侵入标题栏 | `C14 title block region` |

复验输出为 `Detected 6/6 in-memory edits`。[测试](../tests/test_surface_review.py)还会逐字节确认输入未被写回。

**检查边界。** 依赖本例分组、比例、图元顺序和固定坐标。锚点不代表全部字形。实际字形、线宽、打印遮挡、原生 CAD 对象含义、所有表面的适用范围及 Ra 选值依据仍需独立检查。这项回读不能签发通用标准符合性结论。

---

## Surface callout readback

Move the right journal's Ra 1.6 symbol 12 mm left and 3 mm down. The tip still touches a heavy outline, yet it now specifies the groove floor. A text search or a test for contact with any nearby line would miss that change.

Use the commands above from the repository root. The checker needs only Python's standard library and the generated DS-002/B `drawing.svg`. The separate ZWCAD reference PDF, balloon overlay, other layouts and other parts are outside its scope.

```sh
python examples/surface_review.py work/spindle/drawing.svg --challenge
```

**How the checks work**

- The A3 sheet uses paper mm from the top left, with Y increasing down. At centre height 142, the lower edge of the Ø24 bore lies at Y = 154. The upper edges of the Ø48 and Ø50 journals lie at 118 and 117. The script finds the expected 0.50 mm contour span and verifies contact inside its endpoints. The 0.01 mm threshold applies to this sheet comparison only.
- The script checks the rightward extension and material-removal bar. It interpolates the long leg's X coordinate at the height of the Ra text anchor. The anchor must sit to the right of that leg and below the long bar. For C12 the bar is at Y = 107 and the text centre at 109.8.
- C11–C13 specify Ra 1.6 µm. C14 specifies 3.2 µm for the other applicable surfaces. This layout places C14 and its parenthesized basic symbol above the lower-right title block. It has no contact requirement.

**Reproduce the six faults.** After checking the baseline, the program independently changes six in-memory copies. It lifts C12 by 1 mm, moves C13 onto the wrong surface, raises the C11 label above the bar, shifts the C12 label left of the leg, changes C13 to 3.2 and moves C14 into the title block. The example reports `Detected 6/6 in-memory edits`. Omit `--challenge` for the baseline alone. The program prints the input SHA-256 and leaves the file untouched.

Exit 0 indicates agreement with the selected checks and detection of all requested edits. Exit 1 indicates a mismatch or missed edit. Exit 2 indicates invalid input. The check depends on specific groups, primitive order and coordinates. Verify the printed glyphs, actual surface coverage, native CAD semantics and functional basis for the values independently. No standards certification or production release is implied.
