# BrainSlicePlot · data and attribution

This project contains several independently sourced materials. Their terms are specific to the files described below. No separate open-source license has been selected for the original BrainSlicePlot code in this release.

本项目的程序、示例数据和调色板来源不同。下列许可分别适用于对应材料。本版本没有为 BrainSlicePlot 原创代码另行指定开源许可证。

## Macaque · symmetric NMT v2.0 and CHARM level 6

The bundled macaque labels and anatomy come from [TemplateFlow NMT31Sym](https://github.com/templateflow/tpl-NMT31Sym/tree/cee129d0220a19820a49be04296e4a06d1367fe9), res-2, 0.5 mm. TemplateFlow distributes NMT and CHARM under [CC0 1.0](brainsliceplot/references/NMT_LICENSE.txt). The D99 label volume is excluded.

- Cite [Jung et al., 2021](https://doi.org/10.1016/j.neuroimage.2021.117997), [Seidlitz et al., 2018](https://doi.org/10.1016/j.neuroimage.2017.04.063) and [Reveley et al., 2017](https://doi.org/10.1093/cercor/bhw248).
- `charm6.nii.gz` retains the original bilateral labels. `charm6-lr.nii.gz` separates left and right in world coordinates by adding 1000 and 2000 respectively to positive labels. The lookup contains only labels present in the image. `nmt-tissue.nii.gz` maps original code 4 to white matter (1) and 2 and 3 to gray matter (2), leaving other tissue outside the plotted support.
- BrainSlicePlot's example fields are solutions from a simplified model with synthetic extracerebral layers and virtual electrode patches. The model is for testing visualization. The reference illustration supplied no mesh, placement data or numerical field values. See [the model notes](brainsliceplot/references/data.md#macaque-model). The reference image itself is not redistributed.
- Each virtual pair used equal and opposite surface currents. A linear tetrahedral solve used piecewise isotropic conductivities of 0.126, 0.275, 1.654, 0.01 and 0.465 S/m for WM, GM, fluid, skull and scalp respectively. Virtual outer layers used thresholds of 1.75, 3.75 and 6.5 mm on the Gaussian-smoothed distance to the segmented brain. The mesh was generated with iso2mesh's CGAL utility. The example fields correspond to 0.25 mA per pair after linear scaling. They are not a validated dose estimate or an experimental protocol.
- The retained mesh has 52,154 points and 247,457 brain tetrahedra. The two NIfTI maps sample the element containing each voxel centre. The corresponding `model-tissue.nii.gz` distinguishes outside voxels from genuine zeros. TI represents the maximum amplitude of envelope modulation over directions, and tACS represents the magnitude of the in-phase vector sum. The [example table](examples/macaque-scores.tsv) contains TI and tACS means over gray and white matter in the 268 hemisphere-specific CHARM 6 regions.

猕猴示例使用 NMT 群体模板、CHARM 皮层图谱和单独计算的简化电场，不代表参考图片中的原始实验结果。详见[猕猴模型说明](brainsliceplot/references/data.md#macaque-model)。以下人脑示例的来源与条款仅适用于对应数据。

## SimNIBS MNI152

The [SimNIBS example dataset](https://simnibs.github.io/simnibs/build/html/dataset.html) is credited to A. Thielscher (2024). See `readme.txt` in the [v4.1 dataset archive](https://github.com/simnibs/example-dataset/releases/download/v4.1/simnibs4_examples.zip). The dataset and derived example materials here are distributed for non-commercial use under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Cite the following work when publishing results using the examples.

Thielscher A, Antunes A, Saturnino GB (2015). *Field modeling for transcranial magnetic stimulation: a useful tool to understand the physiological effects of TMS?* IEEE EMBC.

- Changes to the source data include the white/gray-matter label image, field simulation, plane intersections, resampling, regional averages and rendered figures. These concern `brainsliceplot/assets/MNI152_tissue_1mm.nii.gz`, the simulation data in `brainsliceplot/assets/demo`, `examples/data` and the figures in `docs`.
- SimNIBS 4.6.0 was used for the simulations. Each pair was solved at 1 mA using the same four-electrode mesh within a montage. The frontal montage uses Fp1–FT8 and Fp2–FT7. The second uses F5–P5 and F6–P6. The TI metric is maximum envelope modulation amplitude. In-phase tACS is the magnitude of the vector sum. Both use V/m.
- The cached FEM sections intersect at MNI (−10, +18, −19) mm. The cached voxel view uses within-tissue node interpolation. Each full 1 mm NIfTI in `examples/data` stores the raw scalar value in the tetrahedron containing the voxel centre. The two full volumes are for the frontal montage. The original head mesh and numerical solver are external to this repository.
- The [solver log](brainsliceplot/references/simulation_QC.txt) includes a mesh-quality warning and estimated current calibration errors of 8.4% and 6.6% for the frontal pairs, 3.8% and 4.6% for the other pairs. The visualization examples retain these results. They are not optimized stimulation protocols.

示例使用 SimNIBS MNI152 头模型，保留原数据的署名和非商业使用条件。内置缓存用于固定三正交切面。两张完整 NIfTI 取体素中心所在四面体的值，可自行移动切面、按区计算均值。仿真中出现过网格质量警告，求解记录列出了电流校准误差。数据供绘图与复现测试使用。

## Brainnetome Atlas

The Brainnetome Center provides the [Brainnetome Atlas](https://atlas.brainnetome.org/download.html). The [AFNI distribution](https://afni.nimh.nih.gov/pub/dist/atlases/brainnetome/brainnetome_dist/) supplies the unmodified 1 mm BN246 label file. The atlas, label names and derived parcel outlines, regional data and figures are subject to the [original attribution, non-commercial and share-alike terms](https://atlas.brainnetome.org/download.html). Retain these terms for atlas-derived materials. For commercial use, contact the rights holder.

Fan L et al. (2016). *The Human Brainnetome Atlas: A New Brain Atlas Based on Connectional Architecture.* Cerebral Cortex, 26(8), 3508–3526. [doi:10.1093/cercor/bhw157](https://doi.org/10.1093/cercor/bhw157).

BN246 标签图、脑区名称、轮廓和相应衍生材料沿用原图谱的署名、非商业使用和相同方式共享条件。内置区域均值以各区与有效组织的交集为分母。灰质统计中，编号 233 在示例模型内无有效灰质体素，按缺失处理。

## Color palettes

Mako and Rocket adapt `tidyplots.mako` and `tidyplots.rocket` from [LeiGuo0812/coloristr](https://github.com/LeiGuo0812/coloristr/blob/7434e8839e6d9bdeef101425c502f6914961e6b9/R/palettes.R#L47-L49). The [source nodes](brainsliceplot/assets/coloristr_source.json) and [MIT notice](brainsliceplot/references/coloristr_LICENSE.md) are included. The adapted palettes reverse the high end, add a common light gray baseline, and adjust the first Mako stop. See [the palette definitions](brainsliceplot/assets/palettes.json).

Mako 与 Rocket 调整了高值方向并统一了灰白低值段。`coloristr` 的 MIT 许可对应所使用的调色板材料。

## Synthetic test data

`tests/fixtures/results.tsv` contains three invented scores to demonstrate negative, positive and zero values. The test suite creates small artificial volumes and tetrahedra in temporary directories. These do not represent participant observations.
