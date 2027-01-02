# BrainSlicePlot 参数手册

在分析目录新建 UTF-8 JSON。命令示例中的脚本可用绝对路径。JSON 路径相对配置文件，命令行路径相对当前工作目录，显式参数优先。不要把数据写入技能目录。完整命令用 `python scripts/brainsliceplot.py --help` 查看。

## 可运行示例

猕猴用法、图谱编号和体素数据见[猴脑设置](macaque.md)。`--species macaque` 选择猕猴显示参数，`--voxel-mm` 与 `--bar-mm` 分别指定采样间距和比例尺长度。用 `--target-id` 选择一个或多个分区编号，可用 `--target-name` 自定义图例。

```bash
python scripts/brainsliceplot.py --demo macaque --style fem --palette warm --out figures/macaque
python scripts/brainsliceplot.py --demo macaque-volume --style smooth --palette ink --out figures/macaque-smooth
python scripts/brainsliceplot.py --demo macaque-roi --palette rocket --out figures/macaque-roi
python scripts/brainsliceplot.py --demo field --style fem --palette warm --boundary tissue --out figures/fem
python scripts/brainsliceplot.py --demo example --style voxel --boundary shared --palette dab --out figures/vox
python scripts/brainsliceplot.py --demo field --style smooth --boundary atlas --palette mako --out figures/smooth
python scripts/brainsliceplot.py --demo field --style fem --palette ink --boundary tissue --out figures/ink
python scripts/brainsliceplot.py --demo roi --formats png pdf svg html --out figures/roi
python scripts/brainsliceplot.py --demo roi-gm --planes coronal sagittal --no-target --out figures/gm
```

## 用户输入模板

ROI 表格可缺省未测分区。CSV 或制表符 TSV 用 UTF-8，首行含 `roi_id` 和指标名，也可用 `id_column` 指定编号列。用 `columns` 选择 1–6 个同量纲数值列。未指定时选编号以外的所有列。编号为图谱中的正整数，不能重复。空白、NA、NaN、null 表示缺失。0 是有效值。自定义图谱可用非连续 ID，背景必须为 0。图谱和组织图须已经配准。内置文件缩写 `@bn246` 和 `@tissue` 分别是 MNI152 1 mm 的 BN246 标签图与示例脑组织掩膜。

```json
{
  "kind": "roi", "atlas": "@bn246", "tissue": "@tissue",
  "table": "results.tsv", "columns": ["t_value"], "unit": "t",
  "palette": "balance", "vmax": 4, "xyz": [-10,18,-19],
  "target": {"labels": [49], "name": "Left A13", "color": "#04D6D6", "show": true},
  "boundary": "atlas", "line": {"color": "#F7F7F4", "width": 0.35, "alpha": 0.28}
}
```

按三维 ROI 平均时，把 table 和 columns 换成下例的 rows，另设 `scope` 为 `all`（默认）、`gm` 或 `wm`。均值使用图谱、模型内组织和所选组织类型的交集，要求三维场图、组织与图谱的尺寸及仿射一致。没有组织图时，可给同网格 mask 或只用图谱非零区。空交集为 NA。已汇总的表格不能重算组织均值。输出 n_grid_voxels 是当前网格的选区体素数，不代表表格原始样本量。图中不同指标的分区轮廓相同。省略 xyz 时在靶区标签的并集内选近几何中心的体素，无靶区则在模型内选择。外部靶区文件需指定 xyz。

```json
{
  "kind": "volume", "xyz": [-10,18,-19], "unit": "V/m", "vmax": 0.45,
  "rows": [{"label":"TI","path":"ti.nii.gz"},{"label":"tACS","path":"ac.nii.gz"}],
  "tissue":"tissues.nii.gz", "tags":[1,2], "atlas":"labels.nii.gz",
  "boundary":"custom", "custom":{"path":"mask.nii.gz","threshold":0.5,"name":"Study mask"},
  "target":{"path":"target.nii.gz","name":"Target"}, "style":"smooth","palette":"mako",
  "layout":{"planes":["coronal","axial","sagittal"],"orientation":"reference","scale":"shared"}
}
```

volume 需要同网格的 1–6 张三维标量图。tissue 是组织图，tags 顺序固定为白质、灰质，默认 [1,2]。若只有脑掩膜可改用 `mask` 路径，无法区分两类组织。对齐的掩膜可按仿射最近邻重采样。图谱与自定义轮廓按仿射定位，脚本不会推断解剖配准。

```json
{
  "kind":"mesh","mesh":"subject.msh","rows":[{"label":"Magnitude","field":"magnE"}],
  "xyz":[-10,18,-19],"unit":"V/m","vmax":0.45,"tags":[1,2],
  "boundary":"tissue","style":"fem","palette":"warm"
}
```

mesh 支持 Gmsh .msh、非结构 .vtu / .vtk 或 .npz（points、从 0 开始的 tet、tags 和逐单元字段）。先 --inspect 核对逐单元字段名，三分量自动取欧氏范数。组织字段 `tag_field` 默认在 .msh 为 gmsh:physical，其他为 tags。不同文件可在 rows 分别写 mesh，保留组织的顶点、单元与标签须匹配。空间采用 RAS 毫米。脚本不会自动转换其他坐标系。

## 外观和导出

- `style` 可用 fem（四面体交面常数）、voxel（近邻方格）、smooth（分组织插值）。volume 不支持 fem。mesh 的 voxel 从同组织体积加权节点场采样，smooth 做截面重心插值。volume 的 smooth 做同组织三线性插值。roi 用 parcel（默认）或 voxel（保留标签阶梯），颜色始终按每区一个数值。设置 `exact:true` 关闭适用轮廓圆整。取样间距 `voxel_mm` 人脑默认 1 mm，猕猴默认 0.5 mm，固定缓存例外。
- `palette` 可用 warm（Amber red）、dab（DAB brown）、mako、rocket、ink（Ink black）。五套配色的 0–10.8% 均从 #F4F4F3 到 #F0EFE9。ink 随后逐渐变为中性灰，在上限达到纯黑 #000000。电场默认 warm，ROI 默认 rocket。带负号的数据用 balance，范围为 [−vmax,+vmax]，零为灰白。未指定 vmax 用输入最大绝对值，全零时用 1。超界饱和。单位默认为 a.u.，电场请显式写 V/m。固定示例有自己的上限和单位。
- `boundary` 可为 tissue、atlas（含外缘）、shared（相邻非零区共边）、custom、none。有图谱时优先 atlas，其次 tissue，否则 none。`custom` 接受 NIfTI 路径或含 path 的对象。可加 labels（指定编号并集）、threshold（大于等于阈值）二选一，或直接取整数标签边界。所有行共用该轮廓。spacing 可指定外部轮廓取样间距。内置 field 示例的 custom 是固定前额 TI ≥ 0.25 V/m。
- `line` 的 color、width（pt）和 alpha（单次描线 0–1）可分别覆盖。ROI 默认 #F7F7F4 / 0.35 / 0.28，邻区共边会叠加。局部场默认 #514B46，tissue 为 0.37 / 0.64，atlas 和 shared 为 0.46 / 0.70，custom 为 0.56 / 0.85。atlas 外缘更细更淡。关闭普通边界不影响靶区。
- `target` 可用图谱 labels 或独立 path（正值标签或二值掩膜），另支持 threshold、spacing、name、show、color、outline、width、halo。独立蒙版不填色，自动裁至显示范围。默认青色 #04D6D6，衬线 #163334，单边 halo 0.52 pt。没有配置靶区时不高亮，内置示例默认高亮。--no-target 关闭。换外部数据要重设示例的靶区、标题与坐标。
- 标题和脚注用 title、caption、note。layout.planes 按给定顺序选择 coronal、axial、sagittal。orientation 可为 reference（冠状左侧 R，轴位左侧 L）、neurological（两者均 L）、radiological（两者均 R）。矢状面左侧为 P。scale 可用 fit（各列独立最大化）或 shared（等毫米比例）。bar_mm 可用 auto、正数或 null 关闭。方向、坐标、图例、色标用 directions、coordinates、legend、colorbar 布尔开关。font_scale 为 0.6–1.5。背景色 background、未分区色 unassigned、缺失色 missing 均置于 layout，建议保持浅色底。
- 默认 formats 为 ["png","pdf"]，dpi 300，可设 60–800。可加 svg、html。HTML 内嵌静态预览，顺序色标可离线切换，不含原始三维数据。ROI 另出 .roi.csv。以输出文件前缀生成 .resolved.json 和 .record.json。配置路径相对新配置文件重写。

## ROI 多层拼图

单选一个方向，按毫米列出 1–24 个平行切点。例如，前额 TI 的 12 层轴位图使用下列命令。参数也可写在 layout 的 cuts、grid_cols（1–6）、sheet_row（从 1 开始）中。图中显示所选指标，结果表仍导出全部指标。拼图固定共用物理尺度，方向标记随设置变化。支持图谱、共边、组织或无边界。多层模式用图谱标签高亮，单独的外部靶区和自定义边界请用标准切面。record 中 displayed_ids 为各切面可见的标签并集。

```bash
python scripts/brainsliceplot.py --demo roi --planes axial --cuts -42 -32 -22 -12 -2 8 18 28 38 48 58 68 --grid-cols 4 --sheet-row 1 --no-target --palette mako --out figures/axial
```

## 跨电脑迁移

`python scripts/brainsliceplot.py --export-runtime 新目录` 会复制独立绘图程序、参考数据和参数说明，不带用户数据、账户信息和 Python 解释器。把生成的目录与项目一起迁移。保留数据与配置的相对目录。跨盘符绝对路径须手动改为目标路径。在 Python 3.12 环境用 `python -m pip install -r scripts/requirements-full.txt` 安装绘图和网格依赖。只处理 NIfTI、ROI 和缓存可改用 requirements.txt。运行 `--project 图名.resolved.json --verify 图名.record.json --out 新前缀` 对照输入与绘图程序文件摘要。该检查不验证配准、参数语义或字体一致性。跨平台字体变化可能改变文本像素。
