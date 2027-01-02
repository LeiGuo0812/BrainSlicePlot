# 示例数据与读图依据

BrainSlicePlot 读取已求解的场、影像或统计表。示例用两种模型展示同一套绘图方法，可用于复现图形和核对统计结果。它们不能用于推断个体刺激剂量或实验效应。

## 两行图各自表示什么

两种模型都使用两对电极。每对电极分别产生一个三维电场。**TI** 取两个场在所有方向上可达到的最大包络调制幅值。**tACS** 取两个场同频同相时矢量和的模。两项指标的单位都是 V/m，物理含义不同。

| 示例 | 人脑 | 猕猴 |
|---|---|---|
| 模型 | SimNIBS MNI152 | 对称 NMT v2.0 上构建的简化模型 |
| 图谱 | BN246 | CHARM 6，示例按半球拆分 |
| 预设切点，RAS mm | (−10, +18, −19) | (−8.25, +30.875, +17.125) |
| 示范场的每对电极电流 | 1 mA | 线性缩放至 0.25 mA |
| 局部场图显示范围 | 0–0.45 V/m | 0–0.60 V/m |
| 区域均值图显示范围 | 0–0.32 V/m | 0–0.50 V/m |

色标最深处可能对应多个超过上限的数值。要比较同一指标的多幅图，请固定量程，同时核对模型、单位、采样方法和统计范围。

## 从网格到体素，再到脑区

1. **有限元切面**沿切平面与四面体的交线划分多边形。每块多边形保留该单元的场值。连续显示时，先在同一组织内计算体积加权节点值，再在切面上插值。
2. **完整三维影像**在每个体素中心查找所在四面体，记录其原始标量值。人脑前额示例使用 1 mm 网格，猕猴使用 0.5 mm 网格。配套组织图用于区分脑外位置和场值为零的脑内位置。
3. **脑区均值**在三维图谱、有效组织和选定组织类型的交集中计算。每个入选体素权重相同，显示切面不参与筛选。`all` 合并灰白质，`gm` 仅取灰质，`wm` 仅取白质。

人脑预存的体素切面有一个区别。它从分组织插值的节点场采样，局部细节可能与完整 NIfTI 中的单元值不同。用完整 NIfTI 复算均值时，应与[三维均值表](../assets/demo/means.csv)对照。

### 可以核对的两行数据

两组示例均纳入分区内有效的灰质和白质体素。下表中的均值保留三位小数。

| 分区 | 编号 | 有效体素 | TI 均值（V/m） | tACS 均值（V/m） |
|---|---:|---:|---:|---:|
| 人脑左侧 A13 | 49 | 6,556 | 0.255 | 0.146 |
| 猕猴左侧 13m | 1032 | 1,387 | 0.378 | 0.446 |

人脑左侧 A13 的 6,556 个体素中，灰质占 5,420 个，白质占 1,136 个。只统计灰质时，TI 和 tACS 均值分别约为 0.230 和 0.141 V/m。人脑编号 233 在示例中没有有效灰质体素，仅统计灰质时该区留空。猕猴的 CHARM 为皮层图谱，未覆盖的组织按未分区显示。

## 选择对应的内置示例

把下表中的参数接在 `python -m brainsliceplot` 后，另给一个输出前缀，如 `--out figures/sample`。使用独立脚本时也可以用 `python scripts/brainsliceplot.py` 调用。

| 想检查的结果 | 人脑 | 猕猴 |
|---|---|---|
| 有限元切面与灰白质交界 | `--demo field --style fem --boundary tissue` | `--demo macaque` |
| 连续场与图谱边界 | `--demo field` | `--demo macaque --style smooth --boundary atlas` |
| 体素方格 | `--demo field --style voxel`，预存切面 | `--demo macaque-volume`，三维影像 |
| 灰质与白质合并均值 | `--demo roi` | `--demo macaque-roi` |
| 仅灰质均值 | `--demo roi-gm` | `--demo macaque-roi-gm` |

人脑预存切面只覆盖给定切点，默认高亮左 A13 与灰质的交集。`--demo example` 可查看第二套人脑电极布局。人脑 ROI 示例使用预存表，猕猴 ROI 示例从随包的三维影像计算。`--demo macaque` 读取完整网格，需要 PyVista 等网格依赖。示例场图在没有另给自定义文件时，可用 `--boundary custom` 显示预设的 TI ≥ 0.25 V/m 轮廓。人脑预存的这条轮廓固定来自前额布局。

## 模型来源和适用范围

<a id="human-model"></a>

### 人脑模型与 BN246

人脑模型来自 A. Thielscher 的 [SimNIBS MNI152 示例数据 v4.1](https://simnibs.github.io/simnibs/build/html/dataset.html)，由 SimNIBS 4.6.0 求解。前额布局为 Fp1–FT8 与 Fp2–FT7，另一布局为 F5–P5 与 F6–P6。每种布局的两个场使用同一四电极网格。[求解记录](simulation_QC.txt)保留了网格质量警告，前额两对电极的估计电流校准误差为 8.4% 和 6.6%，另一布局为 3.8% 和 4.6%。

- 示例数据与相应衍生材料采用 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)。使用时保留署名和非商业使用条件。请引用 Thielscher A, Antunes A, Saturnino GB (2015), IEEE EMBC。
- BN246 采用 [AFNI 分发的 1 mm 标签图](https://afni.nimh.nih.gov/pub/dist/atlases/brainnetome/brainnetome_dist/)。图谱、标签和衍生材料沿用[原图谱的署名、非商业使用及相同方式共享条件](https://atlas.brainnetome.org/download.html)。请引用 [Fan 等，2016，Cerebral Cortex](https://doi.org/10.1093/cercor/bhw157)。

<a id="macaque-model"></a>

### 猕猴模型与 CHARM 6

组织分割和皮层图谱来自 [TemplateFlow NMT31Sym](https://github.com/templateflow/tpl-NMT31Sym/tree/cee129d0220a19820a49be04296e4a06d1367fe9) 的 res-2 和 CHARM scale-6。随包材料采用该库标注的 [CC0 1.0](NMT_LICENSE.txt)。请引用 [Jung 等，2021](https://doi.org/10.1016/j.neuroimage.2021.117997)、[Seidlitz 等，2018](https://doi.org/10.1016/j.neuroimage.2017.04.063) 和 [Reveley 等，2017](https://doi.org/10.1093/cercor/bhw248)。图谱拆分与重编码见[编号和组织图对照](macaque.md)。项目未包含 D99。

示例电场在群体模板上独立计算。脑外层几何和电极贴片为模型假设，原始参考插图没有提供可复用的网格、场值或电极坐标。该模型只用于检查绘图效果。

<details>
<summary>查看网格、介质参数与求解过程</summary>

在脑分割外以平滑距离场构造脑脊液、颅骨与头皮层，距离阈值分别为 1.75、3.75 和 6.5 mm。用 iso2mesh 的 CGAL 工具生成 75,190 个节点、444,092 个四面体。随包的绘图网格保留 52,154 个节点和 247,457 个脑组织单元。

白质、灰质、脑脊液、颅骨和头皮的各向同性电导率依次为 0.126、0.275、1.654、0.01 和 0.465 S/m。每对虚拟电极在表面按面积分配等量反向电流。使用一次四面体有限元求解静态电势，每对先按 0.5 mA 计算，随后线性缩放至 0.25 mA。两次求解的相对残差均小于 2 × 10⁻⁹。

</details>

## 配色来源

Mako 与 Rocket 取自 [coloristr](https://github.com/LeiGuo0812/coloristr/blob/7434e8839e6d9bdeef101425c502f6914961e6b9/R/palettes.R#L47-L49) 的 `tidyplots.mako` 和 `tidyplots.rocket`。使用时反转高值方向、添加共用的灰白低值段，并将 Mako 最浅节点的各通道值减 1。见[原始色值](../assets/coloristr_source.json)、[顺序色表](../assets/palettes.json)和 [MIT 许可](coloristr_LICENSE.md)。Amber red、DAB brown、Ink black 和 Balance 由 BrainSlicePlot 定义。

[返回绘图指南](options.md) · [查图谱编号和切点](macaque.md)
