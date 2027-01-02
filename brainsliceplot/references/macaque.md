# 猕猴脑切片

## 离线示例

下列命令从包含 scripts 的目录运行。安装基础依赖后可运行体素和 ROI 示例。有限元示例读取完整三维网格，请先用 `python -m pip install -r scripts/requirements-full.txt` 安装 PyVista 等依赖。只需要渲染，无需重新求解。

```bash
python scripts/brainsliceplot.py --demo macaque --out figures/fem
python scripts/brainsliceplot.py --demo macaque --style smooth --boundary atlas --palette ink --out figures/smooth
python scripts/brainsliceplot.py --demo macaque-volume --palette dab --out figures/voxel
python scripts/brainsliceplot.py --demo macaque-roi --formats png pdf html --out figures/regions
python scripts/brainsliceplot.py --demo macaque-roi-gm --planes axial --cuts 5 9 13 17 21 25 29 33 --grid-cols 4 --palette mako --no-target --out figures/sheet
python scripts/brainsliceplot.py --demo macaque-volume --xyz 8.25 30.875 17.125 --target-id 2032 --out figures/right
```

`--demo field --species macaque` 与 `--demo macaque` 等效。`--demo roi` 和 `--demo roi-gm` 也支持物种选项。保留色标时使用 `--vmax`。原示例在对称 NMT v2.0 的 RAS 坐标 (−8.25, +30.875, +17.125) mm 穿过左侧 13m。原参考图的坐标空间未知，不能在另一模板上直接套用坐标。

## 自己的数据

用 `"species": "macaque"` 启用 0.5 mm 采样和小脑区轮廓。用户可用 `voxel_mm` 指定其他间距。`layout.bar_mm` 单位是毫米。保持原始三维网格或仿射，不缩放脑形。支持外部 3D 整数图谱、掩膜、.msh、.vtu、.vtk、.npz、NIfTI 和 CSV/TSV。对个体项目用配准到同一空间的实际数据、标签和坐标。切面求交及左右标记均使用 RAS 毫米。`--species` 不执行配准，软件只检查已知内置资源间的物种冲突。

| 内置键 | 含义 |
|---|---|
| `@charm6` | CHARM 第六级，134 个编号，每个编号合并双侧。32 表示双侧 13m |
| `@charm6-lr` | 本项目按世界坐标 x 的正负拆分，134 × 2 个标签。左侧为原 ID 加 1000，右侧加 2000。左 13m 用 1032，右 13m 用 2032 |
| `@nmt-tissue` | 对称 NMT v2.0，0.5 mm。原白质 4 映为 1，皮层及皮层下灰质 2、3 映为 2，其他为 0 |
| `@macaque-mesh` | 示例三维四面体。保留 WM 1、GM 2 和逐单元标量 TI、tACS |
| `@macaque-ti`、`@macaque-tacs` | 三维示例场，单位 V/m，0.5 mm。使用配套 `@macaque-tissue` 表示模型内有效位置及组织 |
| `@macaque-tissue` | 示例每个体素中心所属四面体的组织标签。网格边界与原模板分割略有差异 |

编号对照表见 [charm6.tsv](../assets/macaque/charm6.tsv)。只取 CHARM 标签图中出现的编号。以上编号规则仅适用于随包数据。D99、其他层级 CHARM 和其他物种须按其各自的标签表选区。CHARM 为皮层图谱，未分区组织为浅灰，未提供结果的分区用缺失色，零值进入色标。

若结果已使用本项目拆分编号，在 TSV 中提供 `roi_id` 和 `score` 列，使用下面的 JSON。未给 xyz 时，ROI 模式会在靶区内取接近几何中心的体素。含负值时用 `balance`。

```json
{
  "species": "macaque", "kind": "roi", "table": "results.tsv",
  "atlas": "@charm6-lr", "tissue": "@nmt-tissue",
  "columns": ["score"], "target": {"labels": [1032]},
  "palette": "rocket", "boundary": "atlas", "layout": {"bar_mm": 10}
}
```

网格使用 `kind=mesh` 并给出点坐标、单元场名和组织 tags，体积图使用 `kind=volume` 和 tissue 或 mask。见[参数手册](options.md)。使用 `boundary=custom` 时提供 custom.path 和所需 labels 或 threshold。示例场图未另指定自定义轮廓时使用 TI ≥ 0.25 V/m。关闭靶区用 `--no-target`。改用其他切点请确认其与选定分区相交。头模型任意切片可用 `--xyz` 指定。ROI 多层图使用 `--cuts`。

## 示例数据来源与限制

- 组织与标签来自 [TemplateFlow NMT31Sym](https://github.com/templateflow/tpl-NMT31Sym/tree/cee129d0220a19820a49be04296e4a06d1367fe9) 的 res-2 组织图和 CHARM scale-6。采用该库标注的 [CC0 1.0](NMT_LICENSE.txt)。未打包 D99。请引用 [Jung 等，2021](https://doi.org/10.1016/j.neuroimage.2021.117997)、[Seidlitz 等，2018](https://doi.org/10.1016/j.neuroimage.2017.04.063) 和 [Reveley 等，2017](https://doi.org/10.1093/cercor/bhw248)。
- 本例使用 NMT 群体模板及假定的脑外层几何，独立计算用于演示的电场。没有使用原图的网格、电极坐标或实测数据。该简化模型只用于检查渲染，不用于推断个体剂量或实验效应。
- 在原分割外按平滑的距离场构造脑脊液、颅骨和头皮层。用 iso2mesh 的 CGAL 工具生成 75,190 个节点、444,092 个四面体。两个虚拟电极对在表面按面积分配等量反向电流，使用各向同性分片常数电导率和一次四面体有限元，求解静态电势。计算中每对 0.5 mA，按线性关系将输出场缩放到每对 0.25 mA。两次相对残差均小于 2×10⁻⁹。绘图网格包含 247,457 个脑组织单元。
- TI 为两个场在所有方向上可达的最大包络调制幅值，tACS 为同频同相两场矢量和的模。网格图按单元值填色，连续模式按组织独立插值。NIfTI 数据取各体素中心所在单元的值，ROI 为三维分区与有效组织交集的等体素均值。默认电场图上限为 0.60 V/m，ROI 图上限为 0.50 V/m。显示饱和不修改原始数据。
