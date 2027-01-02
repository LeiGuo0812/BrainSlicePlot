# BrainSlicePlot

[简体中文](README.zh-CN.md) · [Download project](https://github.com/LeiGuo0812/BrainSlicePlot/archive/refs/heads/main.zip) · [Plot your data](#your-data) · [Examples](examples) · [Data and credits](NOTICE.md)

BrainSlicePlot draws coronal, axial and sagittal sections of macaque and human brains from finite-element fields, 3D NIfTI images and regional statistics.

<a id="gallery"></a>
<a id="macaque"></a>
<a id="palettes"></a>
<a id="ink-black"></a>

[![Sagittal, coronal and axial TI fields in macaque and human brains. Columns show Amber red, DAB brown, Mako, Rocket and Ink black.](docs/palettes-fem.png)](docs/palettes-fem.png)

**Sagittal, coronal and axial views run from top to bottom.** Each pair shows the macaque above the human. The temporal interference (TI) field uses one color range per species across all three views. Cyan outlines left 13m in the macaque and left A13 in the human.

From left to right, the `--palette` keys are `warm` (field default), `dab`, `mako`, `rocket` (ROI default) and `ink`.

All five scales start at zero. If any scalar or ROI value to plot is negative, BrainSlicePlot reports the minimum and stops before plotting.

[Plotting script](examples/palette_gallery.py) · [Offline gallery](https://github.com/LeiGuo0812/BrainSlicePlot/releases/download/v1.2.0/BrainSlicePlot_Macaque.html)

## Plot an electric field

Unzip the project and run these commands in the folder containing `pyproject.toml`. Use Python 3.11 or later, preferably 3.12. The examples include precomputed fields, so you can plot them without installing SimNIBS.

```bash
python -m pip install ".[mesh]"
python examples/palette_gallery.py --out figures/palettes
python -m brainsliceplot --project examples/macaque-fem.json --out figures/macaque
python -m brainsliceplot --project examples/fem.json --out figures/human
```

The gallery script generates both the field and ROI figures. Add `--planes coronal axial` to show only the coronal and axial views.

| [Macaque · NMT v2.0](examples/macaque-fem.json) | [Human · MNI152](examples/fem.json) |
|:---:|:---:|
| [![Orthogonal sections through left 13m](docs/macaque-fem.png)](docs/macaque-fem.png) | [![Orthogonal sections through left A13](docs/fem.png)](docs/fem.png) |

In each figure, the top row shows the maximum TI envelope modulation amplitude. The bottom row shows the magnitude of the vector sum for in-phase transcranial alternating current stimulation (tACS). Gray lines trace the gray–white matter boundary.

For NIfTI images, ROI maps or cached human sections, `python -m pip install .` is sufficient. Full meshes, including the macaque FEM example, require `[mesh]`.

## Calculate regional means

```bash
python -m brainsliceplot --project examples/macaque-roi.json --out figures/macaque-regions
python -m brainsliceplot --project examples/means.json --out figures/human-regions
```

[![Regional TI means on the same sagittal, coronal and axial slices as the field gallery. Each pair shows macaque CHARM 6 above and human BN246 below.](docs/palettes-roi.png)](docs/palettes-roi.png)

The mean for each region of interest (ROI) includes all eligible voxels in that 3D region. Moving the slice changes only the visible outline. The examples include gray and white matter. Set `scope` to `gm` for gray matter alone.

| Target and full figure | ID | Eligible voxels | TI (V/m) | tACS (V/m) |
|---|---:|---:|---:|---:|
| [Macaque left 13m](docs/macaque-roi.png) | 1032 | 1,387 | 0.378 | 0.446 |
| [Human left A13](docs/means.png) | 49 | 6,556 | 0.255 | 0.146 |

<a id="your-data"></a>

## Plot your data

Copy a JSON project and update the file paths, units, atlas, coordinates and target. Input paths are relative to the JSON file. `--out` is relative to the working directory.

| Input | Required data | Macaque | Human |
|---|---|---|---|
| Finite-element field | Tetrahedral mesh, tissue tags and cell values | [Mesh template](examples/templates/macaque-mesh.json) | [Mesh template](examples/templates/mesh.json) |
| Voxel map | 3D scalar image and a tissue image or brain mask | [NIfTI](examples/macaque-volume.json) | [NIfTI](examples/volume.json) |
| Regional means | Maps and atlas on the same grid | [CHARM 6](examples/macaque-roi.json) | [BN246](examples/means.json) |
| ROI statistics | CSV or TSV with IDs matching the atlas | [Table](examples/macaque-table.json) | [Table](examples/roi.json) |

Supply `--xyz X Y Z` in RAS millimeters. Align the atlas and masks to the individual image first. The cached human sections have fixed coordinates. Use full NIfTI maps or your own mesh to change the cuts. [Look up CHARM 6 labels](brainsliceplot/assets/macaque/charm6.tsv)

<details>
<summary>Map left and right A13 from two CSV rows</summary>

Save these TI means from the [human example table](brainsliceplot/assets/demo/means.csv) as `scores.csv`.

```csv
roi_id,TI
49,0.255
50,0.268
```

Create `brain.json` in the same folder.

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

[View the result](docs/scores.png). Omitted regions appear as missing. Zero is a measured value.

</details>

## Adjust and reproduce a figure

This command plots an interpolated field in Ink black with a gray–white matter boundary. Open `figures/field.html` to switch among the five palettes offline.

```bash
python -m brainsliceplot --project examples/volume.json --style smooth --boundary tissue --palette ink --formats png pdf html --out figures/field
```

| Option | Settings |
|---|---|
| `--style` | [Elements](docs/ink-fem.png) `fem`, [voxels](docs/voxel.png) `voxel`, [interpolation](docs/smooth.png) `smooth`, [regions](docs/roi.png) `parcel` |
| `--boundary` | Gray–white matter `tissue`, parcel outlines `atlas`, adjacent borders `shared`, user mask `custom`, or `none` |
| `--target-id` | Select labels, set `--target-color` or hide the outline with `--no-target` |
| `--planes` | Choose the views. Combine one view with `--cuts` for an [ROI montage](examples/axial.json) |

The default export includes PNG, PDF, the effective configuration and a run record. ROI projects also produce `.roi.csv`. Keep the source files and their relative paths to verify the inputs and redraw the figure.

```bash
python -m brainsliceplot --project figures/human-regions.resolved.json --verify figures/human-regions.record.json --out checks/human-regions
```

To [use BrainSlicePlot as a skill](brainsliceplot/SKILL.md), copy the [brainsliceplot directory](brainsliceplot) to `.agents/skills/brainsliceplot` and install the dependencies above in the workspace.

[Parameter guide in Chinese](brainsliceplot/references/options.md) · [Methods](brainsliceplot/references/data.md) · [Credits and terms](NOTICE.md)

Non-commercial terms apply to the human example and BN246 derivatives. The macaque fields use a simplified model.
