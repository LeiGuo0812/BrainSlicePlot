"""Sequential Matplotlib palettes for nonnegative fields. The first two stops are fixed."""

import json
from pathlib import Path
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, to_rgb

ROOT = Path(__file__).resolve().parents[2] / "assets"
LEVELS = (0.0, 0.108, 0.198, 0.30, 0.406, 0.50, 0.61, 0.74, 0.87, 1.0)
LOW = ["#f4f4f3", "#f0efe9"]
PALETTES = json.loads((ROOT / "palettes.json").read_text(encoding="utf-8-sig"))


def cmap(name):
    if name == "balance":
        return LinearSegmentedColormap.from_list(
            "balance",
            ["#173969", "#347eb2", "#9fcfda", "#f4f4f3", "#fbc595", "#e95d38", "#931d37"],
            N=1025,
        )
    colors = LOW + PALETTES[name]["high"]
    entry = PALETTES[name]
    if "start" in entry:
        start = float(entry["start"])
        if not LEVELS[1] < start < 1 or len(entry["high"]) < 2:
            raise ValueError("Set start between 0.108 and 1.0 and give two or more high colors.")
        stops = [*LEVELS[:2], *np.linspace(start, 1.0, len(entry["high"]))]
    else:
        stops = LEVELS
        if len(colors) != len(stops):
            raise ValueError("For a custom stop count supply start in palettes.json.")
    for c in colors:
        to_rgb(c)
    return LinearSegmentedColormap.from_list(name, list(zip(stops, colors)), N=1024)


def table(name, n=255):
    return cmap(name)(np.linspace(0.0, 1.0, n), bytes=True)[:, :3].tolist()
