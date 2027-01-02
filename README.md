# BrainSlicePlot

[简体中文](README.zh-CN.md) · [Macaque](#macaque) · [Ink black](#ink-black) · [Example gallery](#gallery) · [Project files](examples) · [Agent skill](brainsliceplot/SKILL.md) · [Data credits](NOTICE.md)

Draw orthogonal human and macaque brain sections from ROI tables, 3D NIfTI maps, or tetrahedral electric fields. BrainSlicePlot keeps the same section coordinates, scale limits, target outlines and typography across conditions. Every export includes a configuration you can run again.

![SimNIBS MNI152 frontal montage. TI above, in-phase tACS below. Cyan outlines mark the gray-matter portion of left A13.](docs/fem.png)

*SimNIBS MNI152 example, finite elements, Amber red. The three planes intersect at (−10, +18, −19) mm. Color saturates above 0.45 V/m. The upper row shows the maximum TI envelope modulation amplitude. The lower row shows the magnitude of the in-phase tACS vector sum.*

## First figure

Download the [v1.2.0 source ZIP](https://github.com/LeiGuo0812/BrainSlicePlot/archive/refs/tags/v1.2.0.zip) and unpack it, or clone the repository. Run the commands below from the project root. Python 3.12 is recommended. The built-in examples run on a CPU without a SimNIBS installation.

```bash
git clone https://github.com/LeiGuo0812/BrainSlicePlot.git
cd BrainSlicePlot
```

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe -m brainsliceplot --project examples/fem.json --out figures/fem
```

**macOS or Linux**

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/python -m brainsliceplot --project examples/fem.json --out figures/fem
```

Open `figures/fem.png` or `figures/fem.pdf`. The examples below use `python` for the virtual environment's interpreter. You can substitute the full path shown above. Install `python -m pip install ".[mesh]"` to read a new tetrahedral mesh. The cached human FEM example works with the base install.

## Macaque

**New in v1.2.0** · [Offline gallery](https://github.com/LeiGuo0812/BrainSlicePlot/releases/download/v1.2.0/BrainSlicePlot_Macaque.html) · [Model and atlas notes](brainsliceplot/references/macaque.md)

![Macaque TI and tACS fields in three planes with left area 13m outlined in cyan](docs/macaque-fem.png)

The full three-dimensional macaque example uses the symmetric NMT v2.0 template. The planes intersect left 13m at RAS (−8.25, +30.875, +17.125) mm. A simplified head model supplies illustrative fields. The shared upper limit is 0.60 V/m for fields and 0.50 V/m for regional means. Scale bars measure 10 mm.

```bash
python -m pip install ".[mesh]"
python -m brainsliceplot --demo macaque --out figures/macaque
python -m brainsliceplot --demo macaque-volume --out figures/voxel
python -m brainsliceplot --demo macaque --style smooth --palette ink --boundary atlas --out figures/ink
python -m brainsliceplot --demo macaque-roi --formats png pdf html --out figures/regions
python examples/macaque_gallery.py --out figures/BrainSlicePlot_Macaque.html
```

| [Voxel grid, 0.5 mm](examples/macaque-volume.json) | [Continuous interpolation, atlas borders](docs/macaque-smooth.png) |
|---|---|
| [![Voxel-centre samples](docs/macaque-volume.png)](docs/macaque-volume.png) | [![Ink black](docs/macaque-smooth.png)](docs/macaque-smooth.png) |

[![CHARM 6 regional means with pale outlines](docs/macaque-roi.png)](docs/macaque-roi.png)

- [The mesh project](examples/macaque-fem.json) requires PyVista. [Volume](examples/macaque-volume.json), [ROI](examples/macaque-roi.json) and [signed table](examples/macaque-table.json) examples run with base dependencies. The table has four synthetic values. Use `--demo macaque-roi-gm` for means within gray matter.
- `@charm6` preserves 134 bilateral labels. In `@charm6-lr`, add 1000 for left or 2000 for right to the original ID. Area 13m is 32 bilaterally or 1032 and 2032 separately. See the [268-row lookup](brainsliceplot/assets/macaque/charm6.tsv). Unassigned tissue is light gray.
- Set `"species": "macaque"` for your own [mesh](examples/templates/macaque-mesh.json) or [volume](examples/templates/macaque-volume.json). Replace all paths, tissue tags, label IDs and RAS coordinates. Use aligned individual data. Selecting species never registers or rescales a subject. In NMT space, `@nmt-tissue` is the template segmentation. `@macaque-tissue` is the example mesh sampled at voxel centres. Both use WM 1 and GM 2.

```bash
python -m brainsliceplot --demo macaque-volume --target-id 2032 --xyz 8.25 30.875 17.125 --out figures/right
python -m brainsliceplot --demo macaque-roi --planes axial --cuts 5 9 13 17 21 25 29 33 --grid-cols 4 --no-target --out figures/sheet
```

## Ink black

New in **v1.1.0**. Ink black keeps the same off-white base as the other sequential palettes. The first 10.8% of the scale runs from `#F4F4F3` to `#F0EFE9`. The rest darkens through neutral grays to `#000000` at the upper limit. The field and ROI defaults remain Amber red and Rocket.

| [Finite elements](examples/ink-fem.json) · 0–0.45 V/m | [BN246 means](examples/ink-roi.json) · 0–0.32 V/m |
|---|---|
| [![Ink black TI and tACS fields with left A13 in cyan](docs/ink-fem.png)](docs/ink-fem.png) | [![Ink black ROI means with light parcel borders](docs/ink-roi.png)](docs/ink-roi.png) |

The two examples preserve the original slice coordinates, target and scale limits for each data type. Select a figure to inspect it at full size. The ROI figure uses a fixed light gray for unassigned tissue, which may look similar to low values.

```bash
python -m brainsliceplot --project examples/ink-fem.json --out figures/ink-fem
python -m brainsliceplot --project examples/ink-roi.json --out figures/ink-roi --formats png html
```

To compare all five sequential palettes, open `figures/ink-roi.html` offline. Use `--palette ink` or `"palette": "ink"` in any nonnegative project. For maps with negative values, select `balance`.

<details>
<summary>View the voxel grid, interpolated sections and 12-slice montage in Ink black</summary>

| [Voxel grid](examples/voxel.json) | [Continuous interpolation](examples/smooth.json) |
|---|---|
| [![Ink black on a 1 mm grid](docs/ink-voxel.png)](docs/ink-voxel.png) | [![Ink black with within-tissue interpolation](docs/ink-smooth.png)](docs/ink-smooth.png) |

[![All 246 BN246 labels across twelve axial sections in Ink black](docs/ink-axial.png)](docs/ink-axial.png)

```bash
python -m brainsliceplot --project examples/voxel.json --palette ink --out figures/ink-voxel
python -m brainsliceplot --project examples/smooth.json --palette ink --out figures/ink-smooth
python -m brainsliceplot --project examples/axial.json --palette ink --out figures/ink-axial
```

</details>

## Gallery

Select an example by passing its JSON to `--project`. For a quick preview, append `--formats png --dpi 100`. Publication exports default to PNG and PDF at 300 dpi for raster content.

| Data and display | Runnable example | Preview |
|---|---|---|
| Element-wise section · Amber red | [fem.json](examples/fem.json) | [Full figure](docs/fem.png) |
| Element-wise section · Ink black | [ink-fem.json](examples/ink-fem.json) | [Full figure](docs/ink-fem.png) |
| BN246 regional means · Ink black | [ink-roi.json](examples/ink-roi.json) | [Full figure](docs/ink-roi.png) |
| 1 mm grid · DAB brown | [voxel.json](examples/voxel.json) | [Full figure](docs/voxel.png) |
| Within-tissue interpolation · Mako | [smooth.json](examples/smooth.json) | [Full figure](docs/smooth.png) |
| BN246 regional means · Rocket | [roi.json](examples/roi.json) | [Full figure](docs/roi.png) |
| Twelve axial sections · Mako | [axial.json](examples/axial.json) | [Full figure](docs/axial.png) |
| Full NIfTI maps at arbitrary cuts | [volume.json](examples/volume.json) | Change `--xyz` in mm |
| Recalculate means from both NIfTIs | [means.json](examples/means.json) | Compare [reference values](brainsliceplot/assets/demo/means.csv) |
| Signed synthetic ROI scores · Balance | [signed.json](examples/signed.json) | [Three-row TSV](examples/results.tsv) |

| DAB brown · voxel grid | Mako · continuous interpolation |
|---|---|
| [![DAB brown and atlas boundaries](docs/voxel.png)](docs/voxel.png) | [![Mako and shared borders](docs/smooth.png)](docs/smooth.png) |

![BN246 ROI means, Rocket palette, light parcel outlines and a cyan target.](docs/roi.png)

*Each parcel carries one full 3D mean. Left A13 (#49) contains 6,556 in-mask voxels. Its values are 0.254687149 V/m for TI and 0.145708183 V/m for in-phase tACS. These are example simulations.*

<details>
<summary>Show all 246 labels across 12 axial sections</summary>

![Twelve axial sections displaying the TI means on the BN246 atlas](docs/axial.png)

</details>

## Adapt a project

Copy an example to your analysis directory. Input paths are relative to the JSON file. Command-line overrides take precedence. Output paths are relative to the working directory.

```bash
python -m brainsliceplot --project examples/fem.json --palette ink --out figures/ink
python -m brainsliceplot --project examples/roi.json --palette mako --no-target --out figures/parcels
python -m brainsliceplot --project examples/volume.json --xyz -24 26 -10 --style smooth --out figures/new_cut
python -m brainsliceplot --project examples/means.json --out figures/recomputed
python -m brainsliceplot --project examples/signed.json --out figures/stats
python -m brainsliceplot --demo roi --formats png pdf svg html --out figures/review
```

| Input | Required information | Rendering |
|---|---|---|
| ROI table | UTF-8 CSV or TSV, unique integer IDs, 1–6 numeric columns and matching labels | `parcel` or `voxel` |
| ROI statistics from volumes | [Aligned scalar volumes and atlas](examples/templates/volume_means.json) on the same grid. Choose `all`, `gm` or `wm` | One mean per 3D region |
| NIfTI | [3D scalar maps with a tissue image or mask](examples/templates/volume.json) | `voxel` or `smooth` |
| Tetrahedra | [Cell field and tissue tags](examples/templates/mesh.json) in Gmsh, VTU, VTK or NPZ | `fem`, `voxel` or `smooth` |

- Use `--inspect path/to/file` to check columns, image affines or cell field names. A three-component element vector is converted to a magnitude. Supply a scalar field for a signed component.
- Use RAS millimetres and aligned anatomical spaces. The built-in `@bn246` and `@tissue` are in the example MNI152 space. Register individual data separately. Plotting does not run an electric field solver.
- For a custom atlas, use a 3D integer NIfTI with background 0. Region numbering may be sparse. Blank, `NA` and omitted measurements are missing. Zero is a measured value. For signed data use `balance` and a symmetric `vmax`.
- Choose `tissue`, `atlas`, `shared`, `custom` or `none` for the internal lines. `target` independently accepts a label list or an aligned mask. The [ROI example](examples/roi.json) shows a light line and cyan target.
- Use `--orientation neurological` or `--orientation radiological` for a consistent left/right convention. With `reference`, the coronal panel has R on the left and the axial panel has L on the left. Check the orientation letters before comparing figures.
- The cached FEM cuts have fixed coordinates. The volumetric examples support new cuts. Their voxel values come from the element containing each voxel centre. The cached voxel preview samples a within-tissue node interpolation. Smoothing changes the display and leaves the simulated mesh unchanged.

See the [parameter manual in Chinese](brainsliceplot/references/options.md) and `python -m brainsliceplot --help`. The [project templates](examples/templates) contain placeholder file names and need your data.

## Reproduce an export

```bash
python -m brainsliceplot --project examples/roi.json --out figures/roi
python -m brainsliceplot --project figures/roi.resolved.json --verify figures/roi.record.json --out checks/roi
```

`.resolved.json` stores effective settings. `.record.json` records input and renderer hashes, software versions, scale limits, target visibility and warnings. The check compares input and renderer hashes. It does not validate registration or enforce identical fonts. Move the original data with your project, preserving relative paths. ROI runs also export `.roi.csv`. Choose a fresh output name or explicitly use `--force` to replace previous outputs.

For strict replay, use the same version that generated the record, for example [v1.1.0](https://github.com/LeiGuo0812/BrainSlicePlot/tree/v1.1.0). Existing project JSON files still work.

## Use as a skill

The self-contained [brainsliceplot](brainsliceplot) directory contains the skill manifest, scripts, reference material and built-in assets. Use this directory as the skill root. In an agent that supports repository skills, copy it to `.agents/skills/brainsliceplot` in the target project. Install the Python dependencies in the interpreter the agent uses. Macaque assets are in `assets/macaque`. The two human volume examples live separately under `examples/data`.

> Use $brainsliceplot to map the score column of my BN246 table. Highlight label 49 in cyan, use Rocket with light parcel borders, and save a PNG, PDF and replay configuration.

## Development

```bash
python -m pip install ".[mesh,test]"
python -m pytest -q
```

For the exact direct dependencies used for the reference figures on Linux with Python 3.12, add `-c brainsliceplot/scripts/requirements-full.txt` to the install command. The tests check all 246 means for both maps, tissue-aware sampling, four mesh formats, target outlines, missing values and replay after moving a project.

## Credits and terms

See [NOTICE.md](NOTICE.md) for the NMT, CHARM, SimNIBS, Brainnetome and coloristr sources, attribution and reuse conditions. The human example data and figures have non-commercial terms. [Simulation details and quality checks](brainsliceplot/references/simulation_QC.txt) accompany the examples.
