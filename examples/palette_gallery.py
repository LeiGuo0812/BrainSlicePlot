"""Compare sagittal TI sections across five sequential palettes.

Run python examples/palette_gallery.py --out figures/palettes with the mesh extra.
Both galleries use the same slice per species, with the target, boundaries
and color limits from each project.
"""

import argparse
from pathlib import Path

import numpy as np
from matplotlib.colors import Normalize

from brainsliceplot.scripts.brainsliceplot import read
from brainsliceplot.scripts.fs.colors import PALETTES, cmap
from brainsliceplot.scripts.fs.draw import INK, MUTED, panel, plt
from brainsliceplot.scripts.fs.geometry import DIRECTIONS
from brainsliceplot.scripts.fs.project import normalize, prepare

EXAMPLES = Path(__file__).resolve().parent
# This plane crosses left 13m and includes both the low posterior and high frontal field.
MACAQUE_X_MM = -4.25
KEYS = ("warm", "dab", "mako", "rocket", "ink")
ROWS = {
    "fem": (("macaque-fem", "Macaque", "NMT v2.0"), ("fem", "Human", "MNI152")),
    "roi": (("macaque-roi", "Macaque", "CHARM 6"), ("roi", "Human", "BN246")),
}
WIDTH, HEIGHT = 1128, 400
LEFT = 148
STEP = (WIDTH - LEFT - 10) / len(KEYS)


def axes(fig, x, y, width, height):
    """Position axes in points from the top left of the page."""
    w, h = fig.get_size_inches() * 72
    ax = fig.add_axes([x / w, 1 - (y + height) / h, width / w, height / h])
    ax.set_axis_off()
    return ax


def label(fig, x, y, text, size=14, color=MUTED, align="center", bold=False):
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


def section_row(fig, project, species, space, center):
    raw = read(EXAMPLES / f"{project}.json")
    raw.setdefault("layout", {})["planes"] = ["sagittal"]
    if raw.get("species") == "macaque":
        raw["xyz"][0] = MACAQUE_X_MM
    config = normalize(raw)
    data, _ = prepare(config, EXAMPLES)
    (view,) = data["views"]
    left, right = DIRECTIONS[view]
    # Use the first field (TI) as supplied by the project, including its upper limit.
    channel = data["channels"][0]
    norm = Normalize(*data["range"], clip=True)
    low, high = data[f"box{view}"]
    w, h = high - low
    span = STEP - 20
    height = span * h / w
    pad = 2 * w / span

    label(fig, 18, center - 34, species, 19, INK, "left", True)
    label(fig, 18, center - 10, space, 15, MUTED, "left")
    coord = format(data["xyz"][0], "+g").replace("-", "−")
    label(fig, 18, center + 12, f"X = {coord} mm", 14, MUTED, "left")
    label(fig, 18, center + 35, f"0–{norm.vmax:.2f} V/m", 15, INK, "left")
    for col, key in enumerate(KEYS):
        x = LEFT + (col + 0.5) * STEP
        top = center - height / 2
        ax = axes(fig, x - span / 2 - 2, top - 2, span + 4, height + 4)
        panel(ax, data, config, view, channel, cmap(key), norm)
        ax.set_xlim(low[0] - pad, high[0] + pad)
        ax.set_ylim(low[1] - pad, high[1] + pad)
        ax.set_aspect("equal")
        label(fig, x - span / 2 + 7, top + 5, left, 11.5, bold=True)
        label(fig, x + span / 2 - 7, top + 5, right, 11.5, bold=True)


def gallery(kind):
    fig = plt.figure(figsize=(WIDTH / 72, HEIGHT / 72), facecolor="white")
    header(fig, "TI field" if kind == "fem" else "TI mean")
    for row, center in zip(ROWS[kind], (144, 310), strict=True):
        section_row(fig, *row, center)
    for y in (69, 220):
        fig.add_artist(plt.Line2D([0.016, 0.984], [1 - y / HEIGHT] * 2, color="#d5d9d6", lw=0.8))
    return fig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("figures/palettes"))
    # Accept the earlier macaque-only project names as aliases for paired views.
    parser.add_argument(
        "--project",
        type=lambda name: name.removeprefix("macaque-"),
        choices=ROWS,
        nargs="+",
        default=list(ROWS),
    )
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for kind in dict.fromkeys(args.project):
        fig = gallery(kind)
        path = args.out / f"palettes-{kind}.png"
        fig.savefig(path, dpi=144, metadata={"Software": "BrainSlicePlot"})
        plt.close(fig)
        print(path)


if __name__ == "__main__":
    main()
