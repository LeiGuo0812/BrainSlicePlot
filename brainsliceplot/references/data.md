# 来源与适用范围

## 猕猴

猕猴的 NMT v2.0 对称模板组织、CHARM 6、示例四面体与三维场图详见[数据和求解说明](macaque.md)。下面的 SimNIBS、BN246 数据和坐标仅用于人脑。

## 人脑与通用配色

- 组织与示例数值源自 SimNIBS MNI152 示例 v4.1，求解为 SimNIBS 4.6.0。示例数据及衍生物为 CC BY-NC 4.0，使用时须保留署名与非商业使用条件。[数据说明](https://simnibs.github.io/simnibs/build/html/dataset.html) 与 [许可](https://creativecommons.org/licenses/by-nc/4.0/)。请引用 Thielscher A, Antunes A, Saturnino GB (2015), IEEE EMBC。示例仅供可视化。求解记录见 [simulation_QC.txt](simulation_QC.txt)。
- BN246 1 mm 标签及名称采用 [AFNI 版](https://afni.nimh.nih.gov/pub/dist/atlases/brainnetome/brainnetome_dist/)，保留原标签图。沿用[原图谱](https://atlas.brainnetome.org/download.html)的署名、非商业使用及相同方式共享条件。引用 Fan L et al. (2016), Cerebral Cortex, [doi:10.1093/cercor/bhw157](https://doi.org/10.1093/cercor/bhw157)。模板仅供对应 MNI152 项目，新被试须先配准。
- Mako、Rocket 由 [coloristr](https://github.com/LeiGuo0812/coloristr/blob/7434e8839e6d9bdeef101425c502f6914961e6b9/R/palettes.R#L47-L49) 的 tidyplots 色表反向加灰白低端，Mako 最浅节点各通道减 1。源节点在 assets/coloristr_source.json，许可见 [coloristr_LICENSE.md](coloristr_LICENSE.md)。Amber red、DAB brown、Ink black 和 Balance 由 BrainSlicePlot 定义。
- 切面缓存仅含两套布局通过 MNI (−10,+18,−19) mm 的三正交求交结果、分组织节点值、1 mm 采样和边界。field 为 Fp1–FT8 与 Fp2–FT7，example 为 F5–P5 与 F6–P6，每对 1 mA。TI 表示最大包络调制幅值，tACS 表示同频同相两电场矢量和的模，二者物理意义不同，单位均为 V/m。默认上限 0.45 V/m，超界显示为最深色。切面缓存靶区为左 A13 与灰质交集。
- ROI 示例使用前额布局的完整三维区域均值表。先取每个 1 mm 体素中心所在四面体的场值，再在 BN246 与有效组织的交集中等体素平均。roi 是灰质 + 白质，roi-gm 仅灰质。#233 在此模型内没有灰质交集。默认上限 0.32 V/m。切换统计范围不收缩显示轮廓。内置表的列来源见 assets/demo/means.csv。新项目自己指定单位、范围和统计口径。
- 本工具只读取已求解结果、标量图、标签和表格，不含头模型求解过程。
