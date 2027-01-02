# BrainSlicePlot

[简体中文](README.zh-CN.md) · [Palette gallery](#palettes) · [Download project](https://github.com/LeiGuo0812/BrainSlicePlot/archive/refs/heads/main.zip) · [Plot your data](#your-data) · [Example files](examples) · [Data and credits](NOTICE.md)

BrainSlicePlot draws human and macaque brain sections from electric fields, 3D images and regional statistics. Use the same planes to examine local field variations and compare means across regions of interest (ROIs).

<a id="gallery"></a>
<a id="macaque"></a>

| Human · MNI152 · left A13 | Macaque · symmetric NMT v2.0 · left 13m |
|:---:|:---:|
| [![Human finite-element sections with left A13 gray matter outlined in cyan](docs/fem.png)](docs/fem.png) | [![Macaque finite-element sections with left area 13m outlined in cyan](docs/macaque-fem.png)](docs/macaque-fem.png) |
| [Figure settings](examples/fem.json) · 0–0.45 V/m | [Figure settings](examples/macaque-fem.json) · 0–0.60 V/m |

Each figure shows coronal, axial and sagittal sections from left to right. Gray lines trace the gray–white matter boundary. Cyan outlines the target. The upper row shows maximum envelope modulation amplitude for temporal interference (TI). The lower row shows the magnitude of the vector sum for in-phase transcranial alternating current stimulation (tACS). **The two rows within each figure share a color scale.** The human and macaque examples use different models and ranges, so color intensity cannot be compared across species.

<a id="palettes"></a>

## Six palettes on the same section

This is the coronal section of the human TI field above (Y = +18 mm). Follow the cyan outline of left A13 to see how each palette distinguishes the target from the surrounding tissue.

[![The same human finite-element section in Amber red, DAB brown, Mako, Rocket, Ink black and Balance](docs/palettes-fem.png)](docs/palettes-fem.png)

The first five panels use the same **0–0.45 V/m** scale. Only the palette changes. **Balance** at bottom right shows TI minus the scale midpoint of 0.225 V/m. Blue marks values below that reference and warm colors mark values above it. This subtraction is only for illustrating a diverging palette.

<details>
<summary>Compare all six palettes on the macaque field through left 13m</summary>

[![Six palettes on a macaque finite-element section through left area 13m](docs/palettes-macaque-fem.png)](docs/palettes-macaque-fem.png)

</details>

<details>
<summary>Compare regional means in human BN246 and macaque CHARM 6</summary>

Each region takes its color from its 3D mean. Light gray marks tissue outside the atlas. In each comparison, Balance uses the midpoint of that figure’s scale as zero.

[![Six palettes applied to human BN246 regional means](docs/palettes-roi.png)](docs/palettes-roi.png)

[![Six palettes applied to macaque CHARM 6 regional means](docs/palettes-macaque-roi.png)](docs/palettes-macaque-roi.png)

</details>

[View the plotting script](examples/palette_gallery.py) · [Download the offline gallery](https://github.com/LeiGuo0812/BrainSlicePlot/releases/download/v1.2.0/BrainSlicePlot_Macaque.html)

## From an electric field to regional means

Unzip the project and open a terminal in the folder containing `pyproject.toml`. Use Python 3.11 or later. We recommend 3.12. The examples include precomputed fields and run on a CPU without SimNIBS.

<details>
<summary>Set up a separate Python environment</summary>

On Windows, run these commands in PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux, run these commands in a terminal.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

If PowerShell restricts script execution, skip activation and substitute `.\.venv\Scripts\python.exe` for `python` in the commands below.

</details>

**Start with the local field.** Install the package once, then run the two plotting commands to reproduce the figures above. Open `figures/human.png` and look inside the cyan outline. Each polygon takes its color from the tetrahedron intersected by the plane.

```bash
python -m pip install ".[mesh]"
python -m brainsliceplot --project examples/fem.json --out figures/human
python -m brainsliceplot --project examples/macaque-fem.json --out figures/macaque
```

For tables, NIfTI maps and cached human sections, `python -m pip install .` is sufficient. Reading a full mesh, including the macaque FEM example, requires the `[mesh]` dependencies above.

**Now look at whole regions.** The first command reads two 3D NIfTI maps of the same human fields and computes a mean for each Brainnetome (BN246) region. The second does the same for the macaque fields with CHARM level 6.

```bash
python -m brainsliceplot --project examples/means.json --out figures/human-regions
python -m brainsliceplot --project examples/macaque-roi.json --out figures/macaque-regions
```

| Human · BN246 | Macaque · CHARM 6 with separate hemispheres |
|:---:|:---:|
| [![A single mean per BN246 region](docs/means.png)](docs/means.png) | [![CHARM 6 means with light borders between neighboring regions](docs/macaque-roi.png)](docs/macaque-roi.png) |
| Left A13 · ID `49` · 6,556 eligible voxels | Left 13m · ID `1032` · 1,387 eligible voxels |
| TI **0.255** · tACS **0.146** V/m | TI **0.378** · tACS **0.446** V/m |

Find ID `49` in `figures/human-regions.roi.csv` to check the two means for left A13. Both include gray and white matter throughout the 3D region. **Moving the cut changes the visible outline while the regional mean stays the same.**

For gray matter alone, set `scope` to `gm` in the project that computes the means. If you have a [table of regional means](brainsliceplot/assets/demo/means.csv), you can [plot it directly](examples/roi.json).

<a id="your-data"></a>

## Plot your data

Decide what each color should represent. The example files in the table run as supplied. To adapt one, copy the JSON and update the input paths, units, atlas, coordinates and target. Pass the new file to `--project`. Input paths are relative to the JSON file. Output paths given to `--out` are relative to your working directory.

| What the color represents | What to supply | Human example | Macaque example |
|---|---|---|---|
| Field in one element | Tetrahedral mesh, tissue tags and a cell field | [Cached cuts](examples/fem.json) | [Full mesh](examples/macaque-fem.json) |
| Local image value | 3D scalar NIfTI maps and a tissue image or brain mask | [1 mm voxels](examples/volume.json) | [0.5 mm voxels](examples/macaque-volume.json) |
| Mean over a 3D region | Maps, atlas and optional tissue image on the same grid | [BN246](examples/means.json) | [CHARM 6](examples/macaque-roi.json) |
| A statistic already computed for each ROI | CSV or TSV with IDs matching the atlas | [t statistics](examples/signed.json) | [Signed scores](examples/macaque-table.json) |

For your own `.msh`, `.vtk`, `.vtu` or `.npz` mesh, start from the [human](examples/templates/mesh.json) or [macaque](examples/templates/macaque-mesh.json) mesh template. The cached human planes are fixed. To move the cuts, use the [full 3D maps](examples/volume.json).

### Plot two rows of ROI data

Suppose you have a statistic for left and right A13 in BN246. Save these two files in the same folder. The t values are fictional and illustrate opposite signs.

`scores.csv`

```csv
roi_id,t_value
49,2.3
50,-2.3
```

`brain.json`

```json
{
  "kind": "roi",
  "table": "scores.csv",
  "columns": ["t_value"],
  "atlas": "@bn246",
  "tissue": "@tissue",
  "target": {"labels": [49], "name": "Left A13"},
  "unit": "t",
  "palette": "balance",
  "vmax": 4
}
```

Run this command from the folder containing both files.

```bash
python -m brainsliceplot --project brain.json --out figures/scores
```

[![Two fictional t statistics, with warm colors for positive values and blue for negative values](docs/scores.png)](docs/scores.png)

The planes automatically intersect left A13. Warm colors indicate positive values and blue indicates negative values on a scale from −4 to +4. Omitted regions appear in the missing-data color. A measured zero maps to the center of the scale.

For scores using the bundled split CHARM 6 labels, set `"species": "macaque"` and use `@charm6-lr` with `@nmt-tissue`. Match both the table and the target to the [label lookup](brainsliceplot/assets/macaque/charm6.tsv). Left and right 13m are `1032` and `2032`. The original `@charm6` uses `32` for bilateral 13m.

<a id="ink-black"></a>

## Adjust the slices and appearance

Choose a [palette on the brain sections](#palettes), then pass its key below to `--palette`. Fields default to `warm` and ROI maps to `rocket`. The five sequential palettes share an off-white low end. `ink` reaches pure black at the upper limit. For data with negative values, use the zero-centered `balance` scale.

![Color scales sampled from the renderer, in order warm, dab, mako, rocket, ink and balance](docs/palettes.png)

| Goal | Setting | Example |
|---|---|---|
| Preserve visible cells | `--style fem` for elements or `--style voxel` for a grid | [Elements](docs/ink-fem.png) · [Voxels](docs/voxel.png) |
| Show a local gradient | `--style smooth` interpolates within tissue types | [Mako](docs/smooth.png) · [Ink black](docs/macaque-smooth.png) |
| Trace anatomy | `--boundary tissue` for gray–white matter, `atlas` for all parcel outlines, `shared` for borders between parcels, `custom` for a separate contour or `none` to hide lines | [Custom mask settings](examples/templates/volume.json) |
| Highlight a target | `--target-id` selects labels, `--target-color` sets the stroke, `--no-target` hides it independently of other lines | [Cyan outline with light borders](docs/ink-roi.png) |
| Follow one measure through a stack | Select one plane for an ROI map and list 1–24 positions with `--cuts` | [12 axial cuts](docs/axial.png) · [Settings](examples/axial.json) |

For example, keep the same human volume data and try an interpolated view in Ink black with a gray–white matter boundary. Command-line overrides leave the JSON unchanged.

```bash
python -m brainsliceplot --project examples/volume.json --style smooth --palette ink --boundary tissue --formats png pdf html --out figures/field
```

Open `figures/field.html` to switch between five sequential palettes offline. For comparisons across figures, use the same units and `--vmax`. Values beyond the display range take the endpoint color. The source values stay intact.

**Check orientation.** Supply `--xyz X Y Z` in RAS world millimeters. By default the left edge of the coronal panel is R and the left edge of the axial panel is L. To put L on the left in both views, use `--orientation neurological`. Register individual data, atlas and masks to a common space before plotting. Species selection only adjusts display settings.

## Save and reproduce a figure

The default export includes PNG, PDF and two JSON files. The `.resolved.json` file captures the effective settings. The `.record.json` file records inputs, software versions, display limits, target visibility and warnings. To reproduce the human regional means, run this from the project root.

```bash
python -m brainsliceplot --project figures/human-regions.resolved.json --verify figures/human-regions.record.json --out checks/human-regions
```

When moving a project, copy the original inputs and keep their relative paths. `--verify` checks the input and renderer files. Check anatomical alignment visually. Choose a fresh output name or use `--force` to replace an existing export.

<details>
<summary>Request a figure in a workspace that supports skills</summary>

Copy the entire [brainsliceplot directory](brainsliceplot) to `.agents/skills/brainsliceplot` and install the dependencies above in the workspace’s Python environment. Keep `examples/data` separately if you want the full human volumes.

> Use $brainsliceplot to map t_value from scores.csv on BN246. Outline left A13 in cyan. Fix the scale at −4 to +4 and return the three orthogonal sections, ROI table and replay settings.

</details>

[Input templates](examples/templates) · [Parameter guide in Chinese](brainsliceplot/references/options.md) · [Example data and methods in Chinese](brainsliceplot/references/data.md) · [Credits and terms](NOTICE.md)

Non-commercial terms apply to the human example and BN246 derivatives. The macaque fields come from a simplified model. Both datasets are for illustrating the plots.
