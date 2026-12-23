# 从 STEP 到二维图 · STEP to drawing

[示例 STEP](../examples/spindle/spindle.step) · [中望机械版 B 图](../examples/spindle/after.pdf) · [工艺和检验编号](../examples/spindle/plan.json) · [投影测试](../tests/test_drawing.py)

## 复现实例

在项目根目录使用 Python 3.10 以上版本的虚拟环境。安装几何内核与 DXF 写入库后，
下列调用会把三份文件写入新目录。目标文件存在时会停止。仅使用可信的本地 STEP 文件。

```sh
python -m pip install "cadquery-ocp>=7.9,<7.10" "ezdxf>=1.4,<2"
python -c "from pathlib import Path as P; from gbmech.drawing import generate; generate(P('examples/spindle/spindle.step'), P('out/ds002'), example=True)"
```

| 文件 | 怎么用 |
|---|---|
| `drawing.svg` | 在浏览器中查看。打印选择横向 A3、100% 比例、零页边距，关闭页眉和页脚。先核对图框尺寸。 |
| `drawing.dxf` | 在 CAD 中按毫米打开模型空间。检查 `VISIBLE`、`AXIS`、`SECTION`、`DIM`、`SYMBOL` 等图层。中文文字样式使用宋体，缺少字体时需要映射。 |
| `projection.json` | 保留输入文件摘要、包围盒、实体体积、圆柱面、视向、各类边和图形句柄。`release` 始终为 `false`。 |

示例采用第一角投影。模型中轴向由 +Z 指向 −Z，取轴左端为零，图中轴向站位
`s = 206 − Z`。B–B 剖切面为 X = 0，保留 X ≤ 0 一侧。端视图从 +Z 观察。
模型先经 Open CASCADE 读取、检查、剖切和消隐，再放到图纸上。几何核对包括
7 个圆柱面、体积、4 个可见的端面圆、28 段剖切交线与 26 段保留侧可见投影。
剖切交线用于裁剪剖面线。保留侧可见投影补出切面后方的棱边。

示例的尺寸和检验要求来自公开的 DS-002 B 版练习资料。程序核对 STEP 的 SHA-256
和特征位置后才应用这些要求。改名不能使另一份 STEP 通过检查。同一几何重新导出
也可能改变摘要，此时使用通用投影并重新确认设计要求。

## 追到具体尺寸

| 关联编号 | 读图依据 |
|---|---|
| D01–D06 | 六段外径按从左到右排列。D05 是槽底直径 44。 |
| C01–C07 | 总长、左轴颈长、左端至凸肩、凸肩宽、右轴颈长、槽宽与直孔直径。 |
| C08–C10 | 内孔圆柱度及两端轴颈相对 A 的径向圆跳动。 |
| C11–C14 | 内孔、两端轴颈和其余表面的粗糙度。 |

例如 C05 量至槽右壁，名义位置为 `206 − 35 = 171 mm`。C06 的槽宽为 7 mm，
所以左壁位于 164 mm。D05 控制槽底外径。三项分别对应位置、宽度和直径。

SVG 使用 `<g id="C05">` 等分组，DXF 模型空间实体的 `GBMECH` 扩展数据记录对应编号。
还可在 `projection.json` 的 `annotation_handles` 中查询句柄。复制、重存或导入后
句柄可能变化，使用前重新核对。以下示例回读 C05 的实际测量值。

```python
import json
from pathlib import Path
import ezdxf

folder = Path("out/ds002")
evidence = json.loads((folder / "projection.json").read_text(encoding="utf-8"))
drawing = ezdxf.readfile(folder / "drawing.dxf")
handle, = evidence["annotation_handles"]["C05"]
dimension = drawing.entitydb[handle]
assert dimension.get_xdata("GBMECH")[0].value == "C05"
assert abs(dimension.get_measurement() - 35) < 1e-6
```

DXF 含 13 个标准 `DIMENSION` 对象，按两端点间距表达轴向和直径尺寸，附自定义
显示块。源 STEP 后续变化不会自动更新二维标注。CAD 重生成尺寸时可能重排文字和引线。
形位框、剖切标记、粗糙度和标题栏使用通用图元。中望机械版原生对象的显示与出图效果
请对照上方 B 图。上述教学草图未经生产签审。

## 换一个模型

```python
from pathlib import Path
from gbmech.drawing import generate

report = generate(Path("part.stp"), Path("out/review"))
print(report["size_mm"], report["dimension_count"])
```

通用模式对一个有效实体生成主视、左视、俯视和中心剖视，不套用示例尺寸。
主视从 −Y 观察，俯视从 +Z 观察，左视从 −X 观察。按模型坐标轴布置，
必要时先调整模型方向。主投影视图显示可见边和虚线，剖视图仅显示保留侧可见边
和剖面线。模型空间的图形采用纸面坐标。`views` 内每项的 `scale`
将局部模型毫米转换为纸面毫米，`sheet_center_mm` 给出放置位置。
尺寸应取自模型和受控要求。通用图没有给出公差、材料、工艺余量或验收标准。

- 限一个有效实体。附属线框和孤立面不参与出图。任意复杂模型的布图、消隐和剖切效果需要人工审查。
- 保留锐边和外轮廓。相切过渡线、曲面接缝和绘图惯例需要独立判断。
  解析直线和完整圆保持为 CAD 图元，圆弧及其他曲线按参数采样为折线。
- `internal` 表示由圆柱面拓扑朝向判断出的内表面候选。部分柱面可能来自圆角或槽端。
  柱面的 `origin` 在轴线上，可能超出实际孔段。请检查面边界、连通性与实际深度。
- 若中心剖切失败或出现开放轮廓，停止使用该视图，另选剖切面并核对图面。
  出图前独立检查尺寸归属、基准方向、孔底、粗糙度、视图净距与图幅。

## English quick reference

Run the first commands from the project root. Open the SVG for an A3 preview
or edit the DXF in CAD. Compare both with the linked ZWCAD Mechanical B print.
The exported DXF uses generic entities and 13 editable linear dimensions with
custom display blocks. The model, explicit annotation intent and inspection plan
are connected by 20 control IDs. For example, C05 locates the right wall of
the groove, C06 controls the width and D05 specifies its root diameter.

Set `example=True` only for the exact supplied spindle. The default mode
produces unannotated first-angle views and a centred section of a trusted
single-solid STEP. The JSON records the units, directions, cut loops, visible
and hidden curves, placement, scale and candidate cylindrical faces. Confirm
the orientation, section and any partial cylindrical faces manually. Arcs
and freeform curves use sampled polylines. The draft is for review only.

```sh
python -m unittest discover -s tests -p "test_drawing.py" -v
```
