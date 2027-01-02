"""Draw the README color comparisons from the packaged examples.

Run python examples/palette_gallery.py --out figures/palettes after installing
BrainSlicePlot with the mesh extra. Each image shows one coronal TI section.
Only the Balance panel uses deviations from the midpoint of the display range.
"""

import argparse
from pathlib import Path

import numpy as np
from matplotlib.colors import Normalize

from brainsliceplot.scripts.brainsliceplot import read
from brainsliceplot.scripts.fs.colors import PALETTES, cmap
from brainsliceplot.scripts.fs.draw import INK, MUTED, panel, plt
from brainsliceplot.scripts.fs.project import normalize, prepare

EXAMPLES = Path(__file__).resolve().parent
PROJECTS = {
    "fem": "Human   /   MNI152   /   Finite elements",
    "macaque-fem": "Macaque   /   NMT v2.0   /   Finite elements",
    "roi": "Human   /   BN246   /   Regional means",
    "macaque-roi": "Macaque   /   CHARM 6   /   Regional means",
}


def signed_view(data, midpoint):
    """Center the displayed TI values in a copy. Keep the other fields intact."""
    view = data.copy()
    channel = data["channels"][0]
    if data["type"] == "roi":
        view["values"] = list(data["values"])
        view["values"][channel] = {
            i: None if v is None else v - midpoint for i, v in data["values"][channel].items()
        }
    else:
        for tissue in (1, 2):
            key = f"p0t{tissue}_cell"
            view[key] = data[key].astype(float, copy=True)
            view[key][:, channel] -= midpoint
    return view


def gallery(project):
    raw = read(EXAMPLES / f"{project}.json")
    raw.setdefault("layout", {})["planes"] = ["coronal"]
    config = normalize(raw)
    data, _ = prepare(config, EXAMPLES)
    high = config["vmax"]
    half = high / 2
    signed = signed_view(data, half)
    low_xy, high_xy = data["box0"]
    w, h = high_xy - low_xy

    # Work in points. Keep the native RAS aspect and the reference R/L convention.
    width = 900
    brain_width = 230
    brain_height = brain_width * h / w
    row_height = brain_height + 98
    height = 68 + 2 * row_height
    fig = plt.figure(figsize=(width / 72, height / 72), facecolor="white")

    def axes(x, y, dx, dy):
        ax = fig.add_axes([x / width, 1 - (y + dy) / height, dx / width, dy / height])
        ax.set_axis_off()
        return ax

    def label(x, y, text, size=12, color=MUTED, align="center", bold=False):
        fig.text(
            x / width,
            1 - y / height,
            text,
            color=color,
            ha=align,
            va="center",
            fontsize=size,
            fontweight="bold" if bold else "normal",
        )

    label(22, 20, PROJECTS[project], 15, INK, "left", True)
    label(878, 20, f"Coronal   Y = {data['xyz'][1]:+g} mm     ·     TI (V/m)", 14, MUTED, "right")
    fig.add_artist(plt.Line2D([0.024, 0.976], [1 - 39 / height] * 2, color="#d5d9d6", lw=0.8))
    for n, key in enumerate((*PALETTES, "balance")):
        row, col = divmod(n, 3)
        x = 150 + 300 * col
        y = 48 + row * row_height
        diverging = key == "balance"
        name = "Balance" if diverging else PALETTES[key]["name"]
        colors = cmap(key)
        norm = Normalize(-half, half, clip=True) if diverging else Normalize(0, high, clip=True)
        label(x, y + 13, name, 18, INK, bold=True)
        label(x - 117, y + 46, "R", 11.5, bold=True)
        label(x + 117, y + 46, "L", 11.5, bold=True)

        ax = axes(x - brain_width / 2 - 2, y + 30, brain_width + 4, brain_height + 4)
        source = signed if diverging else data
        panel(ax, source, config, 0, data["channels"][0], colors, norm)
        pad = w * 2 / brain_width
        ax.set_xlim(high_xy[0] + pad, low_xy[0] - pad)
        ax.set_ylim(low_xy[1] - pad, high_xy[1] + pad)
        ax.set_aspect("equal")

        bar_y = y + brain_height + 46
        bar = axes(x - 109, bar_y, 218, 10)
        bar.imshow(
            np.linspace(0, 1, 1025)[None, :],
            cmap=colors,
            aspect="auto",
            interpolation="nearest",
            vmin=0,
            vmax=1,
        )
        ticks = (f"−{half:g}", "0", f"+{half:g}") if diverging else ("0", f"{half:g}", f"{high:g}")
        for delta, text, align in zip((-109, 0, 109), ticks, ("left", "center", "right")):
            label(x + delta, bar_y + 23, text, 12, MUTED, align)

    label(450, height - 19, f"Balance shows TI minus the scale midpoint ({half:g} V/m).", 13)
    return fig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("figures/palettes"))
    parser.add_argument("--project", choices=PROJECTS, nargs="+", default=list(PROJECTS))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for project in args.project:
        fig = gallery(project)
        path = args.out / f"palettes-{project}.png"
        fig.savefig(path, dpi=120, metadata={"Software": "BrainSlicePlot"})
        plt.close(fig)
        print(path)


if __name__ == "__main__":
    main()
