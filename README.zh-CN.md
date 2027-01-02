# BrainSlicePlot

[English](README.md) · [配色实图](#palettes) · [下载项目](https://github.com/LeiGuo0812/BrainSlicePlot/archive/refs/heads/main.zip) · [用自己的数据绘图](#your-data) · [参数手册](brainsliceplot/references/options.md) · [数据与引用](NOTICE.md)

BrainSlicePlot 把人脑和猕猴的电场、三维影像或脑区统计值画成切片图。既可以在切面上观察局部电场的变化，也可以在同一位置查看整个脑区的均值。

<a id="gallery"></a>
<a id="macaque"></a>

| 人脑 · MNI152 · 左侧 A13 | 猕猴 · 对称 NMT v2.0 · 左侧 13m |
|:---:|:---:|
| [![人脑有限元电场，青线勾勒左侧 A13 灰质](docs/fem.png)](docs/fem.png) | [![猕猴有限元电场，青线勾勒左侧 13m](docs/macaque-fem.png)](docs/macaque-fem.png) |
| [绘图配置](examples/fem.json) · 0–0.45 V/m | [绘图配置](examples/macaque-fem.json) · 0–0.60 V/m |

每幅图从左到右是冠状位、轴位和矢状位。灰线标出灰白质交界，青线标出靶区。上排显示时间干涉刺激（TI）的最大包络调制幅值，下排显示同相经颅交流电刺激（tACS）合成电场的模。**同一幅图的两行共用色标。** 人脑和猕猴示例的模型与量程不同，不能按颜色深浅比较两个物种的场强。

<a id="palettes"></a>

## 同一张切片的六种配色

下图取自上方人脑 TI 电场的冠状切面（Y = +18 mm）。看青线圈出的左侧 A13，比较不同配色下靶区与周围组织的对比度。

[![人脑左侧 A13 的有限元电场切片，依次使用 Amber red、DAB brown、Mako、Rocket、Ink black 和 Balance](docs/palettes-fem.png)](docs/palettes-fem.png)

前五幅共用 **0–0.45 V/m** 色标，只有配色不同。右下角的 **Balance** 用场值减去色标中点 0.225 V/m，蓝色表示低于中点，暖色表示高于中点。这个差值仅用于演示发散配色。

<details>
<summary>查看猕猴左侧 13m 的六种配色</summary>

[![猕猴有限元电场的六种配色，切面穿过左侧 13m](docs/palettes-macaque-fem.png)](docs/palettes-macaque-fem.png)

</details>

<details>
<summary>查看人脑 BN246 和猕猴 CHARM 6 的脑区均值配色</summary>

每个脑区按三维均值着色。浅灰色表示图谱未覆盖的组织。每组图的 Balance 都以该组色标的中点为零。

[![人脑 BN246 脑区均值的六种配色](docs/palettes-roi.png)](docs/palettes-roi.png)

[![猕猴 CHARM 6 脑区均值的六种配色](docs/palettes-macaque-roi.png)](docs/palettes-macaque-roi.png)

</details>

[查看绘图脚本](examples/palette_gallery.py) · [下载离线交互图库](https://github.com/LeiGuo0812/BrainSlicePlot/releases/download/v1.2.0/BrainSlicePlot_Macaque.html)

## 从电场切片到脑区均值

解压项目，在包含 `pyproject.toml` 的目录打开终端。使用 Python 3.11 或更高版本，推荐 3.12。示例已包含计算好的电场，在普通 CPU 上即可绘制，无需安装 SimNIBS。

<details>
<summary>第一次使用 Python 项目？先创建独立环境</summary>

Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS 或 Linux 终端

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

如果 PowerShell 限制脚本执行，可跳过激活，把下文的 `python` 换成 `.\.venv\Scripts\python.exe`。

</details>

**先看局部分布。** 安装一次后，运行下面两条绘图命令，就能得到页首的两张图。打开 `figures/human.png`，观察青线内外的颜色变化。每块多边形的颜色表示对应四面体的场值。

```bash
python -m pip install ".[mesh]"
python -m brainsliceplot --project examples/fem.json --out figures/human
python -m brainsliceplot --project examples/macaque-fem.json --out figures/macaque
```

只画表格、NIfTI 或人脑预存切面时，用 `python -m pip install .` 即可。读取猕猴示例或自己的完整网格时，需要安装上面的 `[mesh]` 依赖。

**再看整个脑区。** 第一条命令读取同一组人脑电场的两张三维 NIfTI 图，按脑网络组图谱（BN246）分区计算均值。第二条命令用猕猴数据和 CHARM 6 做同样的统计。

```bash
python -m brainsliceplot --project examples/means.json --out figures/human-regions
python -m brainsliceplot --project examples/macaque-roi.json --out figures/macaque-regions
```

| 人脑 · BN246 | 猕猴 · CHARM 6 左右分区 |
|:---:|:---:|
| [![BN246 分区图，每个脑区使用一种颜色](docs/means.png)](docs/means.png) | [![CHARM 6 分区图，浅暖白色边界分隔相邻脑区](docs/macaque-roi.png)](docs/macaque-roi.png) |
| 左侧 A13 · 编号 `49` · 6,556 个有效体素 | 左侧 13m · 编号 `1032` · 1,387 个有效体素 |
| TI **0.255** · tACS **0.146** V/m | TI **0.378** · tACS **0.446** V/m |

打开 `figures/human-regions.roi.csv`，找到编号 `49`，就能核对左侧 A13 的两个均值。这里统计的是整个三维分区内的灰质和白质。**移动切面会改变看到的轮廓，脑区均值保持不变。**

若只统计灰质，在计算均值的 JSON 中把 `scope` 改为 `gm`。已有[脑区均值表](brainsliceplot/assets/demo/means.csv)时，可直接[按表绘图](examples/roi.json)。

<a id="your-data"></a>

## 用自己的数据绘图

先想好图中的颜色要代表什么，再从下表选一份能直接运行的配置。

| 颜色代表什么 | 需要的输入 | 人脑示例 | 猕猴示例 |
|---|---|---|---|
| 每个有限元的场值 | 四面体网格、组织编号、逐单元场 | [预存切面](examples/fem.json) | [完整网格](examples/macaque-fem.json) |
| 每个位置的影像值 | 三维标量 NIfTI 和组织图或脑掩膜 | [1 mm 体素](examples/volume.json) | [0.5 mm 体素](examples/macaque-volume.json) |
| 每个脑区的三维均值 | 同一网格上的影像、图谱和可选的组织图 | [BN246](examples/means.json) | [CHARM 6](examples/macaque-roi.json) |
| 已有的脑区统计值 | CSV 或 TSV，编号与图谱一致 | [t 值](examples/signed.json) | [带正负号的分数](examples/macaque-table.json) |

复制配置后，替换数据路径、单位、图谱、切点和靶区。用 `--project` 指向新的 JSON。配置里的相对路径从 JSON 所在目录算起，`--out` 从运行命令的目录算起。

如果你有自己的 `.msh`、`.vtk`、`.vtu` 或 `.npz` 网格，从[人脑网格模板](examples/templates/mesh.json)或[猕猴网格模板](examples/templates/macaque-mesh.json)开始。人脑预存切面的位置固定，想换切点可用[完整三维影像](examples/volume.json)。

### 用两行数据画一张 ROI 图

假设你手里有 BN246 左右 A13 的统计值。在同一目录保存下列两个文件。示例中的 t 值为虚构数据。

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

在这两个文件所在的目录执行绘图命令。

```bash
python -m brainsliceplot --project brain.json --out figures/scores
```

[![两个虚构的 t 值，橙红色为正，蓝色为负，灰色为缺失或未分区组织](docs/scores.png)](docs/scores.png)

程序自动选取穿过左侧 A13 的切面。橙红色和蓝色分别表示正值和负值，范围为 −4 到 +4。表中未列出的脑区按缺失显示。真实的 `0` 位于色标中心。

如果表格采用本项目左右拆分的 CHARM 6 编号，请使用 `"species": "macaque"`、`@charm6-lr` 和 `@nmt-tissue`，并同步替换表格编号和靶区。左、右 13m 分别为 `1032`、`2032`。原版 `@charm6` 用 `32` 表示双侧 13m。[查看编号和空间对应关系](brainsliceplot/references/macaque.md)。

<a id="ink-black"></a>

## 调整切面和外观

选好[切片配色](#palettes)后，把下图的参数名传给 `--palette`。电场默认用 `warm`，ROI 默认用 `rocket`。前五套配色的低值段共用灰白底色，`ink` 在上限达到纯黑。数据含负值时用以零为中心的 `balance`。

![用绘图程序的实际色表生成的六条色带，依次为 warm、dab、mako、rocket、ink 和 balance](docs/palettes.png)

| 想看到的效果 | 设置 | 效果示例 |
|---|---|---|
| 保留单元或体素的边缘 | `--style fem` 用于网格，`--style voxel` 显示方格 | [有限元](docs/ink-fem.png) · [体素](docs/voxel.png) |
| 看清局部梯度 | `--style smooth` 在同一组织内插值 | [Mako](docs/smooth.png) · [墨黑](docs/macaque-smooth.png) |
| 叠加解剖轮廓 | `--boundary tissue` 显示灰白质交界，`atlas` 显示图谱边界，`shared` 只画相邻分区共边。自定义轮廓用 `custom`，隐藏用 `none` | [自定义掩膜配置](examples/templates/volume.json) |
| 强调指定靶区 | `--target-id` 选择图谱编号，`--target-color` 改颜色，`--no-target` 隐藏高亮。靶区与普通边界分别控制 | [浅色边界与青色靶区](docs/ink-roi.png) |
| 展示一个指标在不同层面的位置 | ROI 图选一个方向，用 `--cuts` 列出 1–24 个切面 | [12 层轴位图](docs/axial.png) · [配置](examples/axial.json) |

例如，沿用人脑三维电场，改成连续插值、墨黑配色和灰白质交界。命令行设置只影响本次出图，原配置保持不变。

```bash
python -m brainsliceplot --project examples/volume.json --style smooth --palette ink --boundary tissue --formats png pdf html --out figures/field
```

打开 `figures/field.html` 可在同一张图上离线切换五套顺序配色。跨图比较时，固定相同的单位和 `--vmax`。超出范围的值显示为端点颜色，原始数值保留在数据中。

**核对方向。** 切点 `--xyz X Y Z` 使用 RAS 世界坐标，单位为毫米。默认冠状图左边是 R，轴位图左边是 L。如需两列左边都显示 L，使用 `--orientation neurological`。个体数据必须先与图谱、掩膜配准，选择物种只调整显示设置。

## 保存和复现

默认导出 PNG、PDF 和两份 JSON。`.resolved.json` 保存最终生效的参数，`.record.json` 记录输入、软件版本、色标范围、靶区可见性和警告。在项目根目录运行下列命令，即可核对并重新绘制人脑均值图。

```bash
python -m brainsliceplot --project figures/human-regions.resolved.json --verify figures/human-regions.record.json --out checks/human-regions
```

换电脑时带上原始输入并保留相对目录。`--verify` 核对输入和绘图程序的文件内容，解剖对齐仍需看图确认。再次出图请换一个输出名，确认覆盖时才用 `--force`。

<details>
<summary>在支持项目 Skill 的工作区里用自然语言绘图</summary>

将完整的 [brainsliceplot 目录](brainsliceplot) 放入 `.agents/skills/brainsliceplot`，为工作区的 Python 安装上述依赖。如果要使用人脑完整三维示例，另保留 `examples/data`。

> 用 $brainsliceplot 绘制 scores.csv 中的 t_value。图谱用 BN246，青色标出左侧 A13，色标固定在 −4 到 +4，给我三正交切片、脑区表和可复现的配置。

</details>

[参数、输入模板与常见问题](brainsliceplot/references/options.md) · [示例数据如何计算](brainsliceplot/references/data.md) · [引用与使用条件](NOTICE.md)

人脑示例和 BN246 衍生材料有非商业使用限制。猕猴电场来自简化模型。两组数据供绘图演示使用。
