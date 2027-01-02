# BrainSlicePlot

[English](README.md) · [下载项目](https://github.com/LeiGuo0812/BrainSlicePlot/archive/refs/heads/main.zip) · [用自己的数据绘图](#your-data) · [参数手册](brainsliceplot/references/options.md) · [数据与引用](NOTICE.md)

用 BrainSlicePlot 将有限元电场、三维 NIfTI 影像或 ROI 统计表绘成猕猴和人脑的冠状、轴位和矢状切片。

<a id="gallery"></a>
<a id="macaque"></a>
<a id="palettes"></a>
<a id="ink-black"></a>

[![猕猴和人脑的 TI 有限元电场。三组切片依次为矢状位、冠状位和轴位。五列配色依次为 Amber red、DAB brown、Mako、Rocket 和 Ink black](docs/palettes-fem.png)](docs/palettes-fem.png)

**从上到下依次为矢状位、冠状位和轴位。** 每组上排为猕猴，下排为人脑。同一物种的时间干涉刺激（TI）电场在三个视角下共用色标范围。青线标出猕猴左侧 13m 和人脑左侧 A13。

五列的 `--palette` 参数依次为 `warm`（电场默认）、`dab`、`mako`、`rocket`（ROI 默认）和 `ink`。

五套色标均从零开始。待绘标量或 ROI 结果含负值时，程序报告最小值并停止绘图。

[绘图脚本](examples/palette_gallery.py) · [离线交互图库](https://github.com/LeiGuo0812/BrainSlicePlot/releases/download/v1.2.0/BrainSlicePlot_Macaque.html)

## 绘制电场切片

解压项目，在含 `pyproject.toml` 的目录运行以下命令。推荐 Python 3.12，最低 3.11。示例已包含电场数据，无需安装 SimNIBS。

```bash
python -m pip install ".[mesh]"
python examples/palette_gallery.py --out figures/palettes
python -m brainsliceplot --project examples/macaque-fem.json --out figures/macaque
python -m brainsliceplot --project examples/fem.json --out figures/human
```

配色脚本默认生成电场和 ROI 两张总览图。加上 `--planes coronal axial` 可只绘制冠状位和轴位。

| [猕猴 · NMT v2.0](examples/macaque-fem.json) | [人脑 · MNI152](examples/fem.json) |
|:---:|:---:|
| [![猕猴左侧 13m 三正交电场切片](docs/macaque-fem.png)](docs/macaque-fem.png) | [![人脑左侧 A13 三正交电场切片](docs/fem.png)](docs/fem.png) |

每幅图的上排显示 TI 最大包络调制幅值，下排显示同相经颅交流电刺激（tACS）合成电场的模。灰线标出灰白质交界。

只画 NIfTI、ROI 或人脑预存切面时，用 `python -m pip install .` 即可。猕猴有限元示例和自有网格需要 `[mesh]` 依赖。

## 计算脑区均值

```bash
python -m brainsliceplot --project examples/macaque-roi.json --out figures/macaque-regions
python -m brainsliceplot --project examples/means.json --out figures/human-regions
```

[![与电场总览相同的矢状位、冠状位和轴位切片，按 TI 脑区均值着色。每组上排为猕猴 CHARM 6，下排为人脑 BN246](docs/palettes-roi.png)](docs/palettes-roi.png)

脑区颜色取决于整个三维分区内的体素均值，移动切面只改变可见轮廓。示例合并灰质和白质。仅统计灰质时将 `scope` 设为 `gm`。

| 靶区与完整图 | 编号 | 有效体素 | TI（V/m） | tACS（V/m） |
|---|---:|---:|---:|---:|
| [猕猴左侧 13m](docs/macaque-roi.png) | 1032 | 1,387 | 0.378 | 0.446 |
| [人脑左侧 A13](docs/means.png) | 49 | 6,556 | 0.255 | 0.146 |

<a id="your-data"></a>

## 用自己的数据绘图

复制相应的 JSON，替换文件路径、单位、图谱、切点和靶区。输入路径相对于 JSON 文件，`--out` 相对于当前工作目录。

| 输入 | 所需数据 | 猕猴配置 | 人脑配置 |
|---|---|---|---|
| 有限元电场 | 四面体网格、组织编号、逐单元场值 | [网格模板](examples/templates/macaque-mesh.json) | [网格模板](examples/templates/mesh.json) |
| 体素图 | 三维标量影像和组织图或脑掩膜 | [NIfTI](examples/macaque-volume.json) | [NIfTI](examples/volume.json) |
| 脑区均值 | 同一网格上的影像和图谱 | [CHARM 6](examples/macaque-roi.json) | [BN246](examples/means.json) |
| 已有脑区统计表 | CSV 或 TSV，编号与图谱一致 | [按表绘图](examples/macaque-table.json) | [按表绘图](examples/roi.json) |

切点 `--xyz X Y Z` 使用 RAS 毫米坐标。个体影像须先与图谱和掩膜配准。人脑预存切面位置固定，换切点请用完整 NIfTI 或自有网格。[查阅图谱编号和左右方向](brainsliceplot/references/macaque.md)

<details>
<summary>用两行 CSV 数据绘制左右 A13</summary>

将[人脑示例表](brainsliceplot/assets/demo/means.csv)中左右 A13 的 TI 均值保存为 `scores.csv`。

```csv
roi_id,TI
49,0.255
50,0.268
```

在同一目录创建 `brain.json`。

```json
{
  "kind": "roi", "table": "scores.csv", "columns": ["TI"],
  "atlas": "@bn246", "tissue": "@tissue",
  "target": {"labels": [49], "name": "Left A13"},
  "unit": "V/m", "vmax": 0.32, "palette": "rocket"
}
```

```bash
python -m brainsliceplot --project brain.json --out figures/scores
```

[查看结果](docs/scores.png)。未填写的分区按缺失显示，`0` 是有效值。

</details>

## 调整样式与复现

以下命令用墨黑配色和灰白质边界绘制连续电场。打开 `figures/field.html` 可离线切换五种配色。

```bash
python -m brainsliceplot --project examples/volume.json --style smooth --boundary tissue --palette ink --formats png pdf html --out figures/field
```

| 参数 | 常用设置 |
|---|---|
| `--style` | [有限元](docs/ink-fem.png) `fem`、[体素](docs/voxel.png) `voxel`、[连续插值](docs/smooth.png) `smooth`、[脑区](docs/roi.png) `parcel` |
| `--boundary` | 灰白质 `tissue`、图谱 `atlas`、分区共边 `shared`、自定义 `custom`、隐藏 `none` |
| `--target-id` | 按编号高亮靶区，`--target-color` 改色，`--no-target` 隐藏 |
| `--planes` | 选择切面方向。ROI 图可配合 `--cuts` 生成[多层拼图](examples/axial.json) |

默认导出 PNG、PDF、生效配置和运行记录。ROI 图另存 `.roi.csv`。保留原始输入及其相对路径，即可核对文件并重新出图。

```bash
python -m brainsliceplot --project figures/human-regions.resolved.json --verify figures/human-regions.record.json --out checks/human-regions
```

如需[作为 Skill 使用](brainsliceplot/SKILL.md)，将 [brainsliceplot](brainsliceplot) 目录复制到 `.agents/skills/brainsliceplot`，在工作区安装上述依赖。

猕猴电场来自[简化模型](brainsliceplot/references/data.md#macaque-model)。人脑示例和 BN246 衍生材料[限非商业使用](NOTICE.md)。
