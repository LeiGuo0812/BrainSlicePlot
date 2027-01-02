# 从数据到切片图

先选一份与数据匹配的配置，保存成 UTF-8 编码的 `project.json`。它记录图中每一行的数据来源、切面位置和显示方式。同一套参数适用于人脑与猕猴。

[选输入](#inputs) · [定切面](#planes) · [画边界和靶区](#outlines) · [选色标](#colors) · [排版与导出](#replay) · [排查问题](#checks)

<a id="inputs"></a>

## 一张图里的颜色代表什么

选配置时先区分局部值与区域统计。比如，想看电场峰值在左侧 13m 的哪个位置，就在局部场图上叠加 13m 的轮廓。想报告整个 13m 的平均场强，再计算 ROI 均值。两张图可以沿用同一个切点。

| 你手里的数据 | 配置 | 可选样式 |
|---|---|---|
| 四面体网格上的逐单元场 | [网格与字段](#mesh) | `fem`、`voxel`、`smooth` |
| 三维 NIfTI 标量图 | [局部值](#volume) | `voxel`、`smooth` |
| 三维影像和匹配的分区图 | [按脑区计算均值](#means) | `parcel`、`voxel` |
| 已经汇总的 CSV 或 TSV | [按编号填色](#table) | `parcel`、`voxel` |

下面四份完整配置都可直接使用内置数据。选一份保存后，在同一目录运行以下命令。若使用独立脚本，将 `python -m brainsliceplot` 换成 `python scripts/brainsliceplot.py`（从包含 `scripts` 的目录执行，或写脚本的绝对路径）。读取完整网格需要安装网格依赖。

```bash
python -m brainsliceplot --project project.json --dry-run
python -m brainsliceplot --project project.json --formats png --dpi 100 --out preview/brain
```

第一条命令读取数据并检查范围。第二条生成预览。可以用 `--inspect 文件路径` 查看单个输入的表头、体素仿射矩阵或场名。JSON 里的相对输入路径从该文件所在目录算起，命令行的文件路径从当前目录算起。命令行参数优先。

<a id="mesh"></a>

### 保留有限元切面的多边形

下面的网格包含 TI 和 tACS 两个逐单元标量场。切平面与四面体相交后，`fem` 用该单元的原值填满交面。靶区由独立的图谱定义。

```json
{
  "species": "macaque",
  "kind": "mesh",
  "mesh": "@macaque-mesh",
  "rows": [
    {"label": "TI", "field": "TI"},
    {"label": "tACS", "field": "tACS"}
  ],
  "tags": [1, 2],
  "atlas": "@charm6-lr",
  "target": {"labels": [1032]},
  "xyz": [-8.25, 30.875, 17.125],
  "style": "fem",
  "boundary": "tissue",
  "unit": "V/m",
  "vmax": 0.60
}
```

换成自己的网格时，先查 `field` 对应的逐单元字段名。每个单元可提供一个非负标量或一个三分量向量。程序按向量的欧氏范数着色。仅有节点数据的网格须先转换。

| 输入 | 要核对的字段 |
|---|---|
| Gmsh `.msh` | 默认组织字段 `gmsh:physical` |
| 非结构网格 `.vtk`、`.vtu` | 默认组织字段 `tags` |
| `.npz` | `points` 为 N×3 坐标，`tet` 为从 0 开始的 M×4 顶点索引，`tags` 和场值各有 M 条记录 |

可用 `tag_field` 指定组织字段。`tags` 按白质、灰质的顺序填写两个编号。各行可以分别指定 `mesh`，保留组织的顶点、单元连接及标签必须一致。若网格不同，可先把各个场映射到共同的体素网格。

<a id="volume"></a>

### 在三维影像中查看局部值

下面的配置读入同一模型的两张 0.5 mm NIfTI 图。可试着将 `style` 换成 `smooth`，比较体素边缘和组织内的梯度。

```json
{
  "species": "macaque",
  "kind": "volume",
  "rows": [
    {"label": "TI", "path": "@macaque-ti"},
    {"label": "tACS", "path": "@macaque-tacs"}
  ],
  "tissue": "@macaque-tissue",
  "atlas": "@charm6-lr",
  "target": {"labels": [1032]},
  "xyz": [-8.25, 30.875, 17.125],
  "style": "voxel",
  "boundary": "atlas",
  "unit": "V/m",
  "vmax": 0.60
}
```

- `rows` 放入 1–6 张三维标量图，按给定顺序排成行。每行的 `label` 要唯一，所有影像的尺寸和仿射矩阵须一致。四维图像先选出要展示的帧或指标。
- `tissue` 指向组织分割图，默认白质为 1、灰质为 2。只有脑掩膜时，改用 `"mask": "brain.nii.gz"`，取大于零的部分。这样无法区分灰白质，应选择其他边界类型。场值为零的体素仍然有效。
- 影像和组织图应先完成解剖配准。在 `volume` 模式下，程序可以按仿射矩阵用最近邻方法将组织图或掩膜重采样到场图网格。单独提供掩膜时，掩膜内部按单一组织处理。
- 若只看局部值且没有图谱，可删去 `atlas` 和 `target`，并把 `boundary` 设为 `tissue` 或 `none`。

<a id="means"></a>

### 用同一组影像计算脑区均值

保留数据、图谱和坐标，改用 `kind=roi`。此时每个分区只有一个数，任何穿过它的切面都显示相同的值。下面按灰质计算。

```json
{
  "species": "macaque",
  "kind": "roi",
  "rows": [
    {"label": "TI", "path": "@macaque-ti"},
    {"label": "tACS", "path": "@macaque-tacs"}
  ],
  "tissue": "@macaque-tissue",
  "atlas": "@charm6-lr",
  "scope": "gm",
  "target": {"labels": [1032]},
  "xyz": [-8.25, 30.875, 17.125],
  "unit": "V/m",
  "vmax": 0.50
}
```

所有参与统计的影像、图谱、组织图或掩膜必须在**同一个体素网格**上。程序对每个三维分区内符合条件的体素等权平均。`scope` 改变进入计算的体素，显示时仍沿用分区轮廓。

| `scope` | 每个分区内纳入的体素 |
|---|---|
| `all`（默认） | 有组织图时合并白质和灰质，有脑掩膜时取掩膜内体素，两者都省略时取整个分区 |
| `gm` | 只取灰质，需要组织图 |
| `wm` | 只取白质，需要组织图 |

要核对结果，打开 `.roi.csv`。`n_grid_voxels` 是当前网格中纳入的体素数。某个分区没有符合条件的体素时，该区均值留空。选区内的影像值须为有限数。若想改变统计范围，请从三维影像重新计算。

<a id="table"></a>

### 直接画已经算好的脑区统计量

下面的配置从[人脑示例表](../assets/demo/means.csv)读取两列。每列单独占一行，所有行共用切点和色标。

```json
{
  "kind": "roi",
  "table": "@means",
  "columns": ["ti_mean", "tacs_mean"],
  "atlas": "@bn246",
  "tissue": "@tissue",
  "target": {"labels": [49], "name": "Left A13"},
  "unit": "V/m",
  "vmax": 0.32
}
```

把 `table` 换成 UTF-8 CSV 或 TSV 路径，再把 `columns` 改为实际列名。可选择 1–6 个同量纲指标。省略 `columns` 会读取编号以外的全部列，表里有脑区名称等文本时应明确选列。

- 默认编号列为 `roi_id`，其他列名用 `id_column` 指定。每个编号必须是图谱中存在的唯一正整数。编号可以不连续。不要按表格行号推断脑区。
- 未列出的分区、空白、`NA`、`NaN` 和 `null` 表示缺失。`0` 是有效测量。每个指标至少提供一个有效值。指标名不能占用 `roi_id` 和 `n_grid_voxels`。
- 表格里的统计值会原样呈现。输出的 `n_grid_voxels` 描述当前图谱与显示范围的交集，无法还原原统计的样本量或体素数。

<a id="planes"></a>

## 把切面放在目标位置

`xyz` 为 RAS 世界坐标，单位是毫米。X、Y、Z 分别向右、前、上增大。冠状位固定 Y，轴位固定 Z，矢状位固定 X。输入空间和编号可查[图谱与坐标速查](macaque.md)。

**选择切点。** 三维影像、完整网格和外部靶区掩膜要给定坐标。ROI 图若省略 `xyz`，程序在所选标签与脑组织交集内找接近几何中心的体素。没有可见靶区时，按整个有效脑组织选点。项目已写入 `xyz` 时，改靶区编号不会移动切面。

下面将猕猴示例的靶区和切点一起移至右侧 13m。

```bash
python -m brainsliceplot --demo macaque-volume --target-id 2032 --xyz 8.25 30.875 17.125 --out figures/right
```

**比较多个切面。** ROI 项目可选一个方向，按显示顺序给出 1–24 个不同的毫米坐标。下例展示第一行指标的 12 个轴位切面。

```bash
python -m brainsliceplot --demo roi --planes axial --cuts -42 -32 -22 -12 -2 8 18 28 38 48 58 68 --grid-cols 4 --sheet-row 1 --no-target --palette mako --out figures/axial
```

在 JSON 的 `layout` 内，对应字段为 `planes`、`cuts`、`grid_cols`（1–6 列）和 `sheet_row`（从 1 开始）。拼图共用物理尺度，结果表仍导出全部指标。拼图可用图谱标签高亮，支持 `atlas`、`shared`、`tissue` 或 `none` 边界。外部靶区掩膜和自定义轮廓用于普通切面。运行记录的 `displayed_ids` 列出这组切片覆盖的编号。

### 选择显示精度

| `style` | 颜色如何取得 |
|---|---|
| `fem` | 为每个四面体的交面保留一个值 |
| `voxel` | NIfTI 按最近邻取值，网格从同组织的体积加权节点场采样。ROI 保留标签的阶梯轮廓 |
| `smooth` | 局部场的默认样式。网格在切面三角形内按重心坐标插值，NIfTI 做组织内三线性插值 |
| `parcel` | ROI 默认样式。适当圆整分区外形，每个分区保留一个值 |

`voxel_mm` 控制显示采样间距，人脑默认 1 mm，猕猴默认 0.5 mm。`--exact` 关闭可选的轮廓圆整。插值不会提高原始影像或有限元模型的分辨率。预存人脑切面有固定的坐标和采样间距。

<a id="outlines"></a>

## 分别设置解剖边界和靶区

`boundary` 控制图内细线。有图谱时默认画 `atlas`，只有组织标签时默认画 `tissue`，两者都没有时默认关闭。`target` 单独控制要强调的脑区。可以隐藏全部细线，只保留靶区。

| `boundary` | 描绘的轮廓 | 局部场默认线宽与不透明度 |
|---|---|---|
| `tissue` | 灰白质交界 | 0.37 pt，0.64 |
| `atlas` | 图谱分区边界，外缘更细更淡 | 0.46 pt，0.70 |
| `shared` | 两个非零分区的共边 | 0.46 pt，0.70 |
| `custom` | 用户提供的标签图、二值掩膜或阈值轮廓 | 0.56 pt，0.85 |
| `none` | 隐藏普通边界 | — |

局部场默认细线为 `#514B46`。ROI 图各类细线统一用浅暖白 `#F7F7F4`、0.35 pt、单次不透明度 0.28，相邻轮廓重合处可能更明显。可用 `line.color`、`line.width` 和 `line.alpha` 覆盖。

例如，要用研究范围的外轮廓作细线，同时强调一个独立掩膜，可将以下字段合并到普通切面项目中。将文件名替换为已配准的输入，并指定 `xyz`。

```json
{
  "boundary": "custom",
  "custom": {"path": "study.nii.gz", "threshold": 0.5, "name": "Study area"},
  "line": {"color": "#514B46", "width": 0.45, "alpha": 0.55},
  "target": {"path": "target.nii.gz", "name": "Target", "color": "#04D6D6", "show": true}
}
```

- 图谱选区可写成 `"target": {"labels": [49, 50], "name": "Bilateral A13"}`。独立文件用 `path`。`labels` 取指定整数编号的并集，`threshold` 取大于或等于阈值的位置，两者只能选一个。两者都省略时，靶区取所有正标签，自定义边界保留整数标签间的轮廓。
- `custom` 也可以直接写文件路径。`spacing` 可设置外部轮廓的采样间距，单位为毫米。同一轮廓用于所有行。
- 自定义项目未指定靶区时默认不高亮。指定后默认用青色 `#04D6D6`，衬线 `outline` 为 `#163334`，单侧 `halo` 为 0.52 pt。`width` 在局部场为 1.30 pt，在 ROI 图为 1.23 pt。用 `--target-id`、`--target-name` 和 `--target-color` 临时更改选区与图例，`--no-target` 隐藏高亮。

<a id="colors"></a>

## 让颜色在不同图之间可比

同图的 1–6 行始终共用色标。跨图比较同一个指标时，固定 `unit`、`palette` 和 `vmax`。自有数据的单位默认显示 `a.u.`，电场请明确写入实际单位。

五套顺序配色的范围均为 0 到 `vmax`，低端 10.8% 共用灰白底色（`#F4F4F3` 至 `#F0EFE9`）。待绘标量或 ROI 结果含负值时，程序报告最小值并停止绘图。显式指定的配色必须是下表中的一个键名。

| 配色 | `palette` | 色调 |
|---|---|---|
| Amber red | `warm` | 琥珀朱红，局部场默认 |
| DAB brown | `dab` | 棕色 |
| Mako | `mako` | 青蓝 |
| Rocket | `rocket` | 绯红，ROI 默认 |
| Ink black | `ink` | 中性灰逐渐加深到纯黑 `#000000` |

若未指定上限，普通项目取有效值的最大值，全零时取 1。内置示例有各自的显示范围。超过上限的数值颜色饱和，统计表仍保存原值。

背景、未分区组织、缺失数据和数值零是四种不同状态。默认背景为白色，`layout.unassigned` 为浅灰 `#E6E7E5`，`layout.missing` 为 `#AAA9AF`。数值零由色标决定。低值和未分区组织看起来接近时，用图例和结果表核对。

<a id="replay"></a>

## 排版、导出与复现

`title`、`caption` 和 `note` 分别设置标题与图下说明。下表各项写在 JSON 的 `layout` 对象内。

| 设置 | 默认值和用法 |
|---|---|
| `planes` | `["coronal", "axial", "sagittal"]`。取 1–3 个不同方向，按给定顺序排列 |
| `orientation` | `reference` 时冠状图左边是 R、轴位图左边是 L。`neurological` 让两者左边均为 L，`radiological` 让两者左边均为 R。矢状图左边为 P |
| `scale` | `fit` 让各列分别适应画面。`shared` 使各列中相同的毫米长度在图上一样长。这个设置不改变色标 |
| `bar_mm` | `"auto"` 自动选择，正数指定毫米长度，`null` 隐藏 |
| `directions`、`coordinates`、`legend`、`colorbar` | 方向、坐标、图例、色标均默认开启，可分别设为 `false` |
| `font_scale`、`background` | 字号倍率默认为 1，允许 0.6–1.5。背景默认 `#FFFFFF` |

确定图面后，再输出正式文件。`--out` 填写不含扩展名的文件名前缀。默认生成 PNG、PDF，栅格内容为 300 dpi，`dpi` 可设为 60–800。下面同时保存 SVG 和离线 HTML。

```bash
python -m brainsliceplot --project project.json --formats png pdf svg html --out figures/brain
python -m brainsliceplot --project figures/brain.resolved.json --verify figures/brain.record.json --out checks/brain
```

| 文件 | 用途 |
|---|---|
| `.html` | 含静态预览，不含原始三维数据。可离线切换五套顺序配色 |
| `.roi.csv` | ROI 项目导出的编号、有效网格体素数和各项数值 |
| `.resolved.json` | 本次实际采用的参数。文件路径已按新位置调整，可作为下次绘图的输入 |
| `.record.json` | 输入和绘图程序的校验值、版本、实际范围、显示范围、靶区可见性和提示 |

**换电脑复现。** 保留原始输入、目录关系和同版本的程序。需要独立脚本时，用 `python -m brainsliceplot --export-runtime runtime` 导出到不存在的新目录。它包含程序、内置数据和参考文档。用户数据、Python 解释器和依赖安装包需另行准备。原来的绝对路径应改为新位置。

在目标机器进入导出的目录，用 `python -m pip install -r scripts/requirements-full.txt` 安装依赖。只画 NIfTI、ROI 或预存切面时可用 `scripts/requirements.txt`。用导出目录中的 `scripts/brainsliceplot.py` 运行复验命令。`--verify` 比对输入和绘图程序文件，无法判断配准是否正确，亦不保证不同系统的字体完全一致。

<a id="checks"></a>

## 遇到这些情况时先查什么

| 现象 | 检查方法 |
|---|---|
| 靶区消失或只出现在部分切面 | 核对 `target_visible_in`、标签编号和 `xyz`。改编号时也要检查原来的切点。拼图至少要有一层穿过可见靶区 |
| 左右方向与预期不同 | 先核对方向字母和世界坐标，再看 `orientation`。避免为调整展示而翻转原始数据 |
| 提示网格不一致 | 用 `--inspect` 比较影像尺寸和仿射矩阵，确认解剖配准后再重采样。整数标签用最近邻 |
| 图中大片灰色 | 核对 `valid_parcels` 和 `.roi.csv`，区分图谱未覆盖、统计缺失和实际低值 |
| 高值挤在同一种颜色 | 比较记录中的 `limits` 与 `display`，查看 `messages`。需要扩大范围时对整组图统一改 `vmax` |
| 运行时提示文件已存在 | 换一个 `--out` 前缀，明确要替换同名绘图输出时再加 `--force` |

更多关于模拟条件、默认量程和采样差异的说明见[示例数据与读图依据](data.md)。
