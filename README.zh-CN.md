# BrainSlicePlot

[English](README.md) · [猕猴脑](#macaque) · [墨黑配色](#ink-black) · [示例与配置](examples) · [完整参数手册](brainsliceplot/references/options.md) · [技能入口](brainsliceplot/SKILL.md) · [数据来源与许可](NOTICE.md)

BrainSlicePlot 将人脑或猕猴脑的 ROI 统计表、三维 NIfTI 标量图和四面体有限元电场画成正交脑切片。可在同一幅图中比较 1–6 个条件，也可把同一指标的多个切面排成一张图。所有条件共用色标，靶区与内部边界可独立设置。

![SimNIBS 人脑电场有限元切面，青线标出左侧 A13 的灰质部分](docs/fem.png)

*上排为 TI 最大包络调制幅值，下排为同频同相 tACS 的合成电场模。三张切片相交于 MNI（−10，+18，−19）mm。两行使用相同的 0–0.45 V/m 色标，超过上限的数值显示为最深色。*

## 1　安装并绘制第一张图

下载并解压 [v1.2.0 完整项目](https://github.com/LeiGuo0812/BrainSlicePlot/archive/refs/tags/v1.2.0.zip)，或用 Git 获取源码。

```bash
git clone https://github.com/LeiGuo0812/BrainSlicePlot.git
cd BrainSlicePlot
```

在含有 `pyproject.toml` 的目录打开终端。推荐 Python 3.12。首次安装需要获取依赖，内置示例可以在 CPU 上离线绘制，无需安装 SimNIBS。

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe -m brainsliceplot --project examples/fem.json --out figures/fem
```

**macOS 或 Linux**

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/python -m brainsliceplot --project examples/fem.json --out figures/fem
```

打开 `figures/fem.png` 即可查看首图。默认还会生成 PDF、实际配置和运行记录。下文的 `python` 代表上面的虚拟环境解释器，未激活环境时请替换为对应的完整路径。

如需读取自己的网格，执行 `python -m pip install ".[mesh]"` 安装 PyVista、VTK 和 meshio。人脑固定切面示例可直接使用基础安装。猕猴示例含完整网格，绘制有限元时同样要装网格依赖。

<a id="macaque"></a>

## 猕猴脑 · 左侧 13m

**v1.2.0 新增** · [下载离线交互图库](https://github.com/LeiGuo0812/BrainSlicePlot/releases/download/v1.2.0/BrainSlicePlot_Macaque.html)，打开后可切换五种视图和五套配色。

![猕猴脑电场有限元三正交切面，靶区为左侧 13m](docs/macaque-fem.png)

上排为 TI，下排为同相 tACS。青色勾勒左侧 13m，灰线表示灰白质交界。比例尺为 10 mm。示例来自对称 NMT v2.0 和独立构建的简化有限元模型，仅用于演示绘图。切点在该模板中为 RAS（−8.25，+30.875，+17.125）mm。电场上限为 0.60 V/m，ROI 均值图上限为 0.50 V/m，超过上限的值使用最深色。

```bash
python -m pip install ".[mesh]"
python -m brainsliceplot --demo macaque --out figures/macaque
python -m brainsliceplot --demo macaque-volume --out figures/voxel
python -m brainsliceplot --demo macaque --style smooth --boundary atlas --palette ink --out figures/ink
python -m brainsliceplot --demo macaque-roi --formats png pdf html --out figures/regions
python examples/macaque_gallery.py --out figures/BrainSlicePlot_Macaque.html
```

| [0.5 mm 体素](examples/macaque-volume.json) | [连续插值 · 图谱边界](docs/macaque-smooth.png) |
|---|---|
| [![猕猴体素图](docs/macaque-volume.png)](docs/macaque-volume.png) | [![墨黑连续插值](docs/macaque-smooth.png)](docs/macaque-smooth.png) |

[![CHARM 6 猕猴脑区三维均值，浅暖白边界](docs/macaque-roi.png)](docs/macaque-roi.png)

- 以 [macaque-fem.json](examples/macaque-fem.json) 查看完整网格设置。基础安装即可运行体素和 [ROI](examples/macaque-roi.json) 示例。三维均值合并灰白质，`--demo macaque-roi-gm` 仅计算灰质。
- [分区表格示例](examples/macaque-table.json) 使用四个虚构分数，便于辨别负值、零与缺失值。图谱 `@charm6` 保留 134 个双侧编号。`@charm6-lr` 拆为 268 个左右分区。13m 在原图谱为 32，拆分后左 1032、右 2032。[查看编号](brainsliceplot/assets/macaque/charm6.tsv)。
- 绘制个体脑时复制[网格配置](examples/templates/macaque-mesh.json)或[体积配置](examples/templates/macaque-volume.json)。替换数据、组织标签、图谱、靶区编号和切点，确保处于同一空间。`species` 不执行配准。仅在模板空间使用内置标签。详见[猕猴说明](brainsliceplot/references/macaque.md)。

```bash
python -m brainsliceplot --demo macaque-volume --target-id 2032 --xyz 8.25 30.875 17.125 --out figures/right
python -m brainsliceplot --demo macaque-roi --planes axial --cuts 5 9 13 17 21 25 29 33 --grid-cols 4 --no-target --out figures/sheet
```

<a id="ink-black"></a>

## 墨黑配色 · Ink black

**v1.1.0 新增**。色标前 10.8% 沿用灰白底色，从 `#F4F4F3` 过渡至 `#F0EFE9`，随后经中性灰逐渐加深，在色标上限达到纯黑 `#000000`。电场仍默认使用 Amber red，ROI 仍默认使用 Rocket。

| [有限元切片](examples/ink-fem.json) · 0–0.45 V/m | [BN246 分区均值](examples/ink-roi.json) · 0–0.32 V/m |
|---|---|
| [![墨黑电场分布与青色左侧 A13 靶区](docs/ink-fem.png)](docs/ink-fem.png) | [![墨黑分区均值与浅暖白边界](docs/ink-roi.png)](docs/ink-roi.png) |

两张图分别沿用原示例的切点、靶区和色标范围。点击图片可查看原图。ROI 图中未分区组织使用固定浅灰色，可能与低值脑区接近，可结合边界和图例辨别。

```bash
python -m brainsliceplot --project examples/ink-fem.json --out figures/ink-fem
python -m brainsliceplot --project examples/ink-roi.json --out figures/ink-roi --formats png html
```

在浏览器中打开 `figures/ink-roi.html`，即可离线切换五套顺序配色。已有非负数据项目可直接加 `--palette ink`，或在 JSON 中写入 `"palette": "ink"`。含负值时请选 `balance`。

<details>
<summary>展开墨黑体素图、连续插值图和 12 层轴位拼图</summary>

| [体素切片](examples/voxel.json) | [连续插值](examples/smooth.json) |
|---|---|
| [![墨黑 1 mm 体素切片](docs/ink-voxel.png)](docs/ink-voxel.png) | [![墨黑分组织连续插值](docs/ink-smooth.png)](docs/ink-smooth.png) |

[![墨黑 12 层轴位切片，覆盖 BN246 全部脑区](docs/ink-axial.png)](docs/ink-axial.png)

```bash
python -m brainsliceplot --project examples/voxel.json --palette ink --out figures/ink-voxel
python -m brainsliceplot --project examples/smooth.json --palette ink --out figures/ink-smooth
python -m brainsliceplot --project examples/axial.json --palette ink --out figures/ink-axial
```

</details>

## 2　人脑示例

将配置传给 `--project`。例如，运行 `python -m brainsliceplot --project examples/roi.json --out figures/roi` 可绘制下方 ROI 图。加上 `--formats png --dpi 100` 可快速预览。

| 配置 | 用途 | 对应效果 |
|---|---|---|
| [fem.json](examples/fem.json) | 四面体与切平面求交，按逐单元场值着色 | [Amber red，灰白质交界](docs/fem.png) |
| [ink-fem.json](examples/ink-fem.json) | 有限元切片，保留左 A13 高亮 | [墨黑，灰白质交界](docs/ink-fem.png) |
| [ink-roi.json](examples/ink-roi.json) | BN246 三维均值 | [墨黑，浅暖白边界](docs/ink-roi.png) |
| [voxel.json](examples/voxel.json) | 以 1 mm 方格显示分组织节点场采样 | [DAB brown，图谱边界](docs/voxel.png) |
| [smooth.json](examples/smooth.json) | 分别在灰质和白质内插值 | [Mako，相邻脑区共边](docs/smooth.png) |
| [roi.json](examples/roi.json) | 读取 BN246 三维均值表 | [Rocket，浅暖白边界](docs/roi.png) |
| [axial.json](examples/axial.json) | 12 张轴位切片，Z 从 −42 到 +68 mm | [共显示 246 个分区](docs/axial.png) |
| [volume.json](examples/volume.json) | 读取两张完整的 1 mm NIfTI 电场图 | 可自由改变 `--xyz` |
| [means.json](examples/means.json) | 从两张三维场图重新计算各区均值 | 可核对[原始数值表](brainsliceplot/assets/demo/means.csv) |
| [signed.json](examples/signed.json) | 导入[虚构的三行 TSV](examples/results.tsv)，检验正、负、零和缺失值 | Balance，以零为中心 |

| 体素切片 · DAB brown | 连续插值 · Mako |
|---|---|
| [![体素与图谱边界](docs/voxel.png)](docs/voxel.png) | [![分组织连续插值](docs/smooth.png)](docs/smooth.png) |

![BN246 脑区图，每个分区按三维均值着色，青线高亮左侧 A13](docs/roi.png)

*示例中的左 A13（编号 49）共有 6,556 个有效体素。灰质和白质合并后，TI 均值为 0.254687149 V/m，tACS 均值为 0.145708183 V/m。显示不同切片时，分区均值保持不变。*

<details>
<summary>展开 12 层轴位拼图</summary>

![12 层轴位切片，合计显示 BN246 全部标签](docs/axial.png)

</details>

## 3　换成自己的数据

先用 `python -m brainsliceplot --inspect 文件路径` 查看列名、空间信息或逐单元场名。复制对应的配置文件，改写输入、单位、坐标、标题和靶区。输入路径相对于 JSON，输出路径相对于运行命令时的工作目录。

| 数据 | 准备方法 | 可用风格 |
|---|---|---|
| [ROI 统计表](examples/signed.json) | UTF-8 CSV 或 TSV，以唯一正整数编号匹配图谱。用 `columns` 选择 1–6 个同量纲指标 | `parcel`、`voxel` |
| [从体数据统计 ROI](examples/templates/volume_means.json) | 三维标量图与标签图的尺寸、仿射矩阵须一致。`scope` 可选 `all`、`gm`、`wm` | 每个三维分区一个值 |
| [体素结果](examples/templates/volume.json) | 提供三维标量 NIfTI 和组织图或脑掩膜。可叠加自定义边界与独立靶区 | `voxel`、`smooth` |
| [有限元电场](examples/templates/mesh.json) | 支持 `.msh`、`.vtu`、`.vtk` 和指定结构的 `.npz`。使用四面体逐单元场和组织标签 | `fem`、`voxel`、`smooth` |

`examples/templates` 中的文件名需要替换。图谱和结果须已配准，坐标采用 RAS 毫米。内置的 `@bn246` 与 `@tissue` 对应示例 MNI152 空间。个体数据请使用对应空间的标签、掩膜和切点。

```bash
python -m brainsliceplot --project examples/fem.json --palette ink --out figures/ink
python -m brainsliceplot --project examples/roi.json --palette mako --no-target --out figures/parcels
python -m brainsliceplot --project examples/volume.json --xyz -24 26 -10 --style smooth --out figures/new_cut
python -m brainsliceplot --project examples/means.json --out figures/recomputed
python -m brainsliceplot --project examples/signed.json --out figures/stats
python -m brainsliceplot --demo roi --formats png pdf svg html --out figures/review
```

## 4　常用设置

| 参数 | 设置 |
|---|---|
| `species` | `human` 或 `macaque`，默认采样间距分别为 1 mm、0.5 mm。用 `--voxel-mm` 和 `--bar-mm` 指定间距及比例尺 |
| `palette` | 电场默认 `warm`，ROI 默认 `rocket`。另有 `dab`、`mako` 和墨黑 `ink`。五套顺序色均保留灰白低值段，`ink` 在色标上限达到纯黑。带负号的数据用 `balance` |
| `vmax` | 比较条件时固定同一上限。Balance 使用 ±vmax，色标超限不改变原值 |
| `boundary` | `tissue` 灰白质交界，`atlas` 图谱边界，`shared` 分区共边，`custom` 自定义，`none` 关闭 |
| `line` | ROI 默认 `#F7F7F4`、0.35 pt、单次描线不透明度 0.28。局部场为 `#514B46`，线宽和不透明度随边界类型变化 |
| `target` | `labels` 指定一个或多个编号，`path` 使用独立掩膜。`show` 切换显示，默认描线 `#04D6D6` |
| `layout` | 控制方向、毫米比例、图例和色标。`cuts` 支持单方向 1–24 个 ROI 切面，`grid_cols` 选择 1–6 列 |
| `formats` | 默认 PNG、PDF，栅格内容 300 dpi。可选 SVG 和可离线查看的 HTML，顺序色图可切换配色 |

完整选项见[参数手册](brainsliceplot/references/options.md)。手册中的 `python scripts/brainsliceplot.py` 从技能目录执行，已安装时可替换为 `python -m brainsliceplot`。

- 参考图采用冠状位左侧 R、轴位左侧 L 的排版。若希望两列方向一致，选择 `--orientation neurological` 或 `--orientation radiological`。
- 体数据的 0 是有效数值。ROI 表中空白、NA 或未提供的脑区按缺失处理。标签图的背景编号为 0。
- 缓存切面只包含固定坐标。要移动切面，请读取三维体数据或自己的网格。连续插值用于显示，不会提高求解网格的分辨率。
- 三分量单元场自动取向量模。要显示带符号的分量，请预先导出标量。三维数据的例图与缓存体素图采用不同的采样方式，细节可见[数据说明](NOTICE.md)。

## 5　跨电脑复现

```bash
python -m brainsliceplot --project examples/roi.json --out figures/roi
python -m brainsliceplot --project figures/roi.resolved.json --verify figures/roi.record.json --out checks/roi
```

`.resolved.json` 保存生效参数及文件位置。`.record.json` 保存输入和程序文件的校验值、软件版本、色标、可见靶区及提示。ROI 另导出 `.roi.csv`。迁移时请连同原始输入一起复制并保持相对路径。复验会核对数据与绘图程序，配准和不同系统的字体仍需检查。默认保护同名输出，确认替换时再添加 `--force`。

原有项目 JSON 可以继续使用。用 `--verify` 严格复验旧记录时，请使用生成记录时的版本，例如 [v1.1.0](https://github.com/LeiGuo0812/BrainSlicePlot/tree/v1.1.0)。

## 6　作为技能调用

复制整个 [brainsliceplot 目录](brainsliceplot) 到支持项目技能的工作区，例如 `.agents/skills/brainsliceplot`。保留 [SKILL.md](brainsliceplot/SKILL.md)、`agents`、`scripts`、`assets` 和 `references` 的相对位置。将依赖装到智能体使用的 Python 环境中。内置猕猴网格和体积数据在 `assets/macaque`。人脑的完整三维示例在项目根目录下的 `examples/data`，按需另行保留。

> 用 $brainsliceplot 绘制我上传的 BN246 结果表，选取 score 列，使用 Rocket 和浅暖白色边界，青色高亮左 A13，输出三正交 PNG、PDF 和复现配置。

## 7　运行测试

```bash
python -m pip install ".[mesh,test]"
python -m pytest -q
```

如需使用绘制参考图时的 Linux 与 Python 3.12 直接依赖版本，在安装命令中加入 `-c brainsliceplot/scripts/requirements-full.txt`。示例数据使用条款、引用和仿真质量记录见[来源说明](NOTICE.md)及[求解记录](brainsliceplot/references/simulation_QC.txt)。
