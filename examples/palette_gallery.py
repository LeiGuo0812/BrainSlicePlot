"""Compare orthogonal TI sections across five sequential palettes.

Run python examples/palette_gallery.py --out figures/palettes with the mesh extra.
Use --planes coronal axial to select views in display order. Field and ROI
galleries share a cut point per species and keep each project's color limits.
"""

import argparse
from pathlib import Path

import numpy as np
from matplotlib.colors import Normalize

from brainsliceplot.scripts.brainsliceplot import read
from brainsliceplot.scripts.fs.colors import PALETTES, cmap
from brainsliceplot.scripts.fs.draw import INK, MUTED, panel, plt
from brainsliceplot.scripts.fs.geometry import DIRECTIONS, NAMES, PLANES
from brainsliceplot.scripts.fs.project import normalize, prepare

EXAMPLES = Path(__file__).resolve().parent
# The three cuts meet in left 13m. The cached human cuts meet in left A13.
MACAQUE_XYZ_MM = (-4.25, 29.875, 17.125)
KEYS = ("warm", "dab", "mako", "rocket", "ink")
ROWS = {
    "fem": (("macaque-fem", "Macaque", "NMT v2.0"), ("fem", "Human", "MNI152")),
    "roi": (("macaque-roi", "Macaque", "CHARM 6"), ("roi", "Human", "BN246")),
}
# Macaque and human row heights in points. Use the same grid in both figures.
ROW_HEIGHTS = {"sagittal": (148, 176), "coronal": (134, 198), "axial": (224, 224)}
WIDTH, HEADER, LEFT = 1170, 69, 190
STEP = (WIDTH - LEFT - 10) / len(KEYS)


def axes(fig, x, y, width, height):
    """Position axes in points from the top left of the page."""
    w, h = fig.get_size_inches() * 72
    ax = fig.add_axes([x / w, 1 - (y + height) / h, width / w, height / h])
    ax.set_axis_off()
    return ax


def label(fig, x, y, text, size=14, color=MUTED, align="center", bold=False, rotation=0):
    w, h = fig.get_size_inches() * 72
    fig.text(
        x / w,
        1 - y / h,
        text,
        color=color,
        ha=align,
        va="center",
        fontsize=size,
        fontweight="bold" if bold else "normal",
        rotation=rotation,
    )


def header(fig, caption):
    label(fig, 18, 23, caption, 18, INK, "left", True)
    label(fig, 18, 48, "Low to high", 14, MUTED, "left")
    for col, key in enumerate(KEYS):
        x = LEFT + (col + 0.5) * STEP
        label(fig, x, 23, PALETTES[key]["name"], 19, INK, bold=True)
        bar = axes(fig, x - 82, 42, 164, 11)
        bar.imshow(
            np.linspace(0, 1, 1025)[None, :],
            cmap=cmap(key),
            aspect="auto",
            interpolation="nearest",
            vmin=0,
            vmax=1,
        )


def load_project(project, planes):
    raw = read(EXAMPLES / f"{project}.json")
    raw.setdefault("layout", {})["planes"] = list(planes)
    if raw.get("species") == "macaque":
        raw["xyz"] = list(MACAQUE_XYZ_MM)
    config = normalize(raw)
    data, _ = prepare(config, EXAMPLES)
    return config, data


def section_row(fig, config, data, species, space, view, center, row_height):
    axis = PLANES[view][0]
    left, right = DIRECTIONS[view]
    # Use the first field (TI) as supplied by the project, including its upper limit.
    channel = data["channels"][0]
    norm = Normalize(*data["range"], clip=True)
    low, high = data[f"box{view}"]
    w, h = high - low
    scale = min((STEP - 20) / w, (row_height - 30) / h)
    span, height = w * scale, h * scale
    pad = 2 / scale
    top = center - height / 2

    label(fig, 60, center - 34, species, 19, INK, "left", True)
    label(fig, 60, center - 10, space, 15, MUTED, "left")
    coord = format(data["xyz"][axis], "+g").replace("-", "−")
    label(fig, 60, center + 12, f"{'XYZ'[axis]} = {coord} mm", 14, MUTED, "left")
    label(fig, 60, center + 35, f"0–{norm.vmax:.2f} V/m", 15, INK, "left")
    for col, key in enumerate(KEYS):
        x = LEFT + (col + 0.5) * STEP
        ax = axes(fig, x - span / 2 - 2, top - 2, span + 4, height + 4)
        panel(ax, data, config, view, channel, cmap(key), norm)
        ax.set_xlim(low[0] - pad, high[0] + pad)
        ax.set_ylim(low[1] - pad, high[1] + pad)
        if left == "R":  # The reference coronal view places anatomical right on the left.
            ax.invert_xaxis()
        ax.set_aspect("equal")
        label(fig, x - span / 2 + 7, top + 5, left, 11.5, bold=True)
        label(fig, x + span / 2 - 7, top + 5, right, 11.5, bold=True)


def gallery(kind, planes=tuple(ROW_HEIGHTS)):
    rows = [
        (*load_project(project, planes), species, space) for project, species, space in ROWS[kind]
    ]
    height = HEADER + sum(sum(ROW_HEIGHTS[p]) for p in planes)
    fig = plt.figure(figsize=(WIDTH / 72, height / 72), facecolor="white")
    header(fig, "TI field" if kind == "fem" else "Mean TI by ROI")

    def rule(x1, y1, x2, y2, color):
        fig.add_artist(
            plt.Line2D(
                [x1 / WIDTH, x2 / WIDTH], [1 - y1 / height, 1 - y2 / height], color=color, lw=0.8
            )
        )

    y = HEADER
    for plane in planes:
        view = NAMES.index(plane.capitalize())
        heights = ROW_HEIGHTS[plane]
        end = y + sum(heights)
        label(fig, 23, (y + end) / 2, NAMES[view], 19, INK, bold=True, rotation=90)
        rule(14, y, WIDTH - 18, y, "#c7cfcc")
        rule(44, y + 14, 44, end - 14, "#d5d9d6")
        rule(60, y + heights[0], WIDTH - 18, y + heights[0], "#e4e8e6")
        for row, size in zip(rows, heights, strict=True):
            section_row(fig, *row, view, y + size / 2, size)
            y += size
    return fig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("figures/palettes"))
    parser.add_argument(
        "--planes",
        choices=ROW_HEIGHTS,
        nargs="+",
        default=list(ROW_HEIGHTS),
        help="One or more views in display order (default: sagittal coronal axial).",
    )
    # Accept the earlier macaque-only project names as aliases for paired views.
    parser.add_argument(
        "--project",
        type=lambda name: name.removeprefix("macaque-"),
        choices=ROWS,
        nargs="+",
        default=list(ROWS),
    )
    args = parser.parse_args()
    if len(args.planes) != len(set(args.planes)):
        parser.error("Specify each plane only once.")
    args.out.mkdir(parents=True, exist_ok=True)
    for kind in dict.fromkeys(args.project):
        fig = gallery(kind, args.planes)
        path = args.out / f"palettes-{kind}.png"
        fig.savefig(path, dpi=144, metadata={"Software": "BrainSlicePlot"})
        plt.close(fig)
        print(path)


if __name__ == "__main__":
    main()
