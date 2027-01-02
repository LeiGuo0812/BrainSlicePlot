---
name: brainsliceplot
description: "用 BrainSlicePlot 绘制人脑、猴脑或猕猴脑的 ROI、体素及四面体电场切片。适用于 SimNIBS、Gmsh、VTK、NIfTI、MNI152、BN246、NMT v2、CHARM、13m 靶区、自定义图谱和 ROI 表。Use for human or macaque brain sections, ROI maps, FEM electric fields, tissue and atlas contours, target highlights and reproducible exports."
---

# BrainSlicePlot 脑切片绘图

以本文件所在目录为根目录。用自带 Python 脚本生成可核查的科研图，沿用用户当前的项目和数据空间。不要由图片反推场值，不生成模拟结果冒充用户数据。

## 选输入

先确认物种和空间。人脑沿用原配置。猴脑以猕猴为内置示例，使用 `"species": "macaque"`。个体脑沿用用户的 RAS 毫米坐标、组织和图谱，切勿将 MNI152、BN246 或 NMT 标签直接套到其他空间。换物种不会执行配准。

## 猕猴切片

- 按[猕猴用法与编号](references/macaque.md)操作。参考图风格用 `python scripts/brainsliceplot.py --demo macaque --out figures/macaque`，需 `scripts/requirements-full.txt` 中的网格依赖。仅装基础依赖时可用 `--demo macaque-volume` 或 `--demo macaque-roi`。说明切片使用对称 NMT v2.0 和简化示例电场，原图片的数值、坐标、个体及电极位置无法由图片还原。
- 在内置 `@charm6-lr` 中，左、右 13m 分别是 1032、2032。原生 `@charm6` 的 32 合并双侧。外部图谱使用其自己的编号。仅在已配准的对应空间使用内置图谱。保持人脑绘图的配色、图例、边界和高亮规则。猕猴默认以 0.5 mm 采样，示例使用 10 mm 比例尺。

## 数据和显示

1. 先看已有配置、表头、单位、图谱编号、体素仿射或逐单元字段。用 `python scripts/brainsliceplot.py --inspect 文件路径` 查看。依赖不全时在独立 Python 3.12 环境安装 `scripts/requirements.txt`，新四面体网格改用 `scripts/requirements-full.txt`。随包示例不需 SimNIBS。
2. 按 [配置与参数](references/options.md) 在项目工作目录写入 JSON。相对数据路径以该 JSON 位置为准。脚本路径用技能根目录的绝对路径。不要把用户输入或输出写到技能目录。
3. 一张 ROI 表用 `kind=roi`、`table` 和指定的整数图谱。可选提供同网格场图 `rows` 代替表格，按整个三维分区算均值。仅当已确认使用 Brainnetome 246 区及对应编号时才用 `@bn246`。需要多层拼图时按手册用 --cuts。只叠加图谱线的局部电场图仍为 `volume` 或 `mesh`。
4. 三维 NIfTI 标量用 `volume`，同时给 tissue 或 mask。逐单元场用 `mesh`。FEM 切片只适用于四面体网格和内置切面缓存。需要标量分量时勿用自动取模代替，应先提取该标量。体素与网格的世界坐标是 RAS 毫米。切面坐标、配准或电场字段确实缺失时，再向用户确认。不要给个体结果套用示例 MNI 坐标。
5. 默认保持三正交切面、毫米比例尺、方向标记、同单位共用色标。非负数据可选五套灰白低值顺序色。用户要灰白渐变至纯黑、墨黑或 Ink black 时选 `ink`，保留原色标、边界和高亮设置。含负数时选 `balance`，明确说明对称范围，不截去负值。比较条件时固定同一上限。选区独立于内部边界。不要对分区 ID 做连续插值。

## 执行与复验

```bash
python scripts/brainsliceplot.py --project project.json --dry-run
python scripts/brainsliceplot.py --project project.json --out figures/brain
python scripts/brainsliceplot.py --project figures/brain.resolved.json --verify figures/brain.record.json --out check/brain
```

- 若只需演示，明确标记示例。用 `--demo field` 看 TI 与 tACS，`--demo example` 看另一布局，`--demo roi` 或 `--demo roi-gm` 看 BN246。示例切点为左 A13。其他项目按数据配置。参考 [来源与适用范围](references/data.md)。
- 先用 `--formats png --dpi 100` 另存预览，目视检查左右、遮罩、单位、色标饱和、靶区、标题和图例。查看记录中的 messages、target_visible_in 和 valid_parcels。明确标注缺失或仅少数切面可见的靶区。勿把显示平滑当作求解精度提高。使用新的文件名前缀，只有在用户要替换时加 `--force`。
- 默认交付 PNG 和 PDF。按需输出 SVG、可切换配色的离线 HTML、ROI 汇总 CSV、复现配置与记录。指出统计范围、单位和任何假设。对外分享前检查路径、表头和图中文字，避免泄露标识。
- 需要跨机器复现时，保留项目相对目录和输入数据，按 [迁移说明](references/options.md) 导出绘图运行环境。原始数据和依赖安装包不会自动复制。不要宣称已完成头模型求解或自动配准。
