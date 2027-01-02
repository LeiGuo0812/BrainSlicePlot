---
name: brainsliceplot
description: "用 BrainSlicePlot 绘制人脑、猴脑或猕猴脑的 ROI、体素及四面体电场切片。适用于 SimNIBS、Gmsh、VTK、NIfTI、MNI152、BN246、NMT v2、CHARM、13m 靶区、自定义图谱和 ROI 表。Use for human or macaque brain sections, ROI maps, FEM electric fields, tissue and atlas contours, target highlights and reproducible exports."
---

# BrainSlicePlot 脑切片绘图

从用户已有的数据出图。保留用户指定的空间、统计范围、单位和版式。只有参考图片时，可用内置数据演示样式，须说明模型和数值的来源。不要从图片推算原始场值、电极位置或个体坐标。

## 先确定颜色代表什么

检查用户的配置和文件。用 `--inspect 文件路径` 读取表头、NIfTI 仿射或四面体字段。按照[输入与绘图指南](references/options.md)选择一种输入。

| 用户想看 | 项目设置 | 核对重点 |
|---|---|---|
| 已经算好的脑区指标 | `kind=roi`，给 `atlas`、`table` 和 `columns` | 按整数编号匹配，区分缺失和零 |
| 每个脑区的三维均值 | `kind=roi`，给 `atlas` 和体数据 `rows` | 图谱、组织和影像同网格，确认 `scope` |
| 切面内的局部分布 | `kind=volume`，给标量图 `rows` 和 `tissue` 或 `mask` | 指定 RAS 毫米切点，各行使用同一网格 |
| 四面体上的电场 | `kind=mesh`，给 `mesh`、逐单元 `field` 和组织 `tags` | 三分量向量按模长绘制，标量须非负 |

给电场叠加图谱边界时仍保留局部值。只有需要按区着色时才选 ROI 模式。先尝试从现有材料确定物种、图谱编号、坐标和指标。会改变结果的关键信息仍缺失时再询问用户。

## 确认切面与样式

- 按[图谱与坐标速查](references/macaque.md)核对空间。人脑示例使用 MNI152 和 BN246，猕猴示例使用对称 NMT v2.0 和 CHARM 6。个体项目用已配准的实际标签和坐标。`species` 仅控制显示，不能代替配准。
- 沿用用户的选区。标签靶区用 `target.labels`，独立掩膜用 `target.path`。ROI 标签靶区可自动选切点。用户只想换配色时保留切点、靶区、边界、单位和色标范围。
- 默认画三正交切片，保留方向、毫米比例尺和共享色标。多层 ROI 图只选一个方向。不要插值脑区编号。解释平滑仅改变显示。
- 只用 `warm`、`dab`、`mako`、`rocket` 和 `ink` 五套顺序配色。电场默认 `warm`，ROI 默认 `rocket`。仅将同量纲指标放在同一色标下。
- 色标从零开始。待绘标量或 ROI 结果含负值时，停止绘图并报告最小值。保留原始符号，不要自动截断、平移或取绝对值。旧配置指定了不支持的配色时，先说明可选项。
- 制作双物种配色对照图时，上排猕猴，下排人脑，五列依次使用上述配色。每排固定切点、场值、靶区和量程，分别标出两个物种的色标范围。

需要样图时选用[有明确来源的示例](references/data.md)。复现参考图的多边形纹理时选有限元切面。两个物种共用边界、配色和高亮参数。

| 样图 | 人脑 | 猕猴 |
|---|---|---|
| 有限元与灰白质交界 | `--demo field --style fem --boundary tissue` | `--demo macaque` |
| 体素方格 | `--demo field --style voxel` | `--demo macaque-volume` |
| 全组织或仅灰质均值 | `--demo roi` 或 `--demo roi-gm` | `--demo macaque-roi` 或 `--demo macaque-roi-gm` |

## 出图与交付

以本文件所在目录定位脚本。下列命令里的 `scripts/brainsliceplot.py` 在其他工作目录下改用绝对路径。若缺依赖，在独立 Python 3.12 环境安装 `scripts/requirements.txt`，读取完整网格时用 `scripts/requirements-full.txt`。把项目、用户数据和输出留在分析目录。项目内的相对路径从 JSON 文件所在目录计算。

```bash
python scripts/brainsliceplot.py --project project.json --dry-run
python scripts/brainsliceplot.py --project project.json --formats png --dpi 100 --out preview/brain
python scripts/brainsliceplot.py --project project.json --out figures/brain
```

1. 核对预览里的左右、组织范围、单位、色标上限、靶区和图例。检查运行记录中的 `messages`、`target_visible_in` 和 `valid_parcels`。指出切面未覆盖的靶区、数据缺失和显示饱和。只在用户要求替换时使用 `--force`。
2. 默认交付 PNG 和 PDF，按需加 SVG 或离线 HTML。附上生效配置和记录，ROI 项目另附汇总 CSV。简述图中统计量、组织范围和关键假设。分享前检查路径、表头和图中标识。
3. 需要复现时，连同原始输入按[保存与迁移说明](references/options.md#replay)检查。`--verify` 核对输入和绘图程序文件。单独确认解剖对齐。
