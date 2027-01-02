"""All modes share world-space axes and common paper geometry."""

import numpy as np
import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.colors import Normalize
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.lines import Line2D
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.font_manager import fontManager
from .geometry import image, PLANES, NAMES
from .colors import cmap, PALETTES

fonts = {f.name for f in fontManager.ttflist}
preferred = [
    "Arial",
    "Liberation Sans",
    "DejaVu Sans",
    "Microsoft YaHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "Noto Sans CJK JP",
    "SimHei",
]
mpl.rcParams.update(
    {
        "font.family": [f for f in preferred if f in fonts],
        "font.size": 13,
        "text.color": "#191e20",
        "axes.unicode_minus": True,
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
        "path.simplify": False,
        "text.usetex": False,
        "text.parse_math": False,
    }
)
INK = "#191e20"
MUTED = "#55605f"
BOUND = {
    "atlas": "Atlas boundaries",
    "tissue": "Gray–white matter",
    "shared": "Shared borders",
    "custom": "Custom boundary",
    "none": "",
}
STYLE = {
    "parcel": "3D ROI values",
    "smooth": "Continuous interpolation",
    "fem": "Finite elements",
    "voxel": "Voxel grid",
}


def path(rings):
    return Path.make_compound_path(*(Path(np.vstack((r, r[0])), closed=True) for r in rings))


def patch(ax, p, face, color, width, alpha=1):
    ax.add_patch(
        PathPatch(
            p,
            facecolor=face,
            edgecolor=color,
            linewidth=width,
            alpha=alpha,
            joinstyle="round",
            capstyle="round",
        )
    )


def panel(ax, d, c, j, ch, colors, norm):
    opt = c["layout"]
    roi = d["type"] == "roi"
    if roi:
        shapes = {k: path(rings) for k, rings in d[f"parcel{j}"].items()}
        if -1 in shapes:
            patch(ax, shapes[-1], opt["unassigned"], "none", 0)
        for i, p in shapes.items():
            if i < 1:
                continue
            v = d["values"][ch][i]
            col = opt["missing"] if v is None else colors(norm(v))
            patch(ax, p, col, col, 0.16)
    elif c["style"] == "fem":
        for t in (1, 2):
            key = f"p{j}t{t}_"
            if key + "tri" not in d:
                continue
            v = d[key + "xy"][d[key + "tri"]]
            fc = colors(norm(d[key + "cell"][:, ch]))
            ax.add_collection(
                PolyCollection(
                    v,
                    closed=True,
                    facecolors=fc,
                    edgecolors="none",
                    linewidths=0,
                    antialiased=False,
                    rasterized=True,
                    zorder=1,
                )
            )
    else:
        f, t, ex = image(d, j, c["style"], d["density"])
        rgba = colors(norm(f[:, :, ch]), bytes=True)
        rgba[t == 0, 3] = 0
        ax.imshow(
            rgba,
            extent=ex,
            origin="lower",
            interpolation="nearest" if c["style"] == "voxel" else "hanning",
            interpolation_stage="rgba",
            zorder=1,
        )
    line = c["line"]
    alpha = line["alpha"]
    width = line["width"]
    b = c["boundary"]
    if b != "none" and alpha:
        if b == "atlas" and roi:
            for i, p in shapes.items():
                if i > 0:
                    patch(ax, p, "none", line["color"], width, alpha)
        else:
            parts = {
                "tissue": ["gmwm"],
                "custom": ["custom"],
                "shared": ["adjbrain"],
                "atlas": ["outerbrain", "adjbrain"],
            }[b]
            for name in parts:
                q = d.get(name + str(j), [])
                if not len(q):
                    continue
                out = name == "outerbrain"
                style = dict(
                    color=line["color"],
                    linewidth=width * (0.35 / 0.46 if out else 1),
                    alpha=alpha * (0.48 / 0.70 if out else 1),
                    zorder=3,
                )
                if q.ndim == 3:
                    ax.add_collection(
                        LineCollection(q, capstyle="round", joinstyle="round", **style)
                    )
                else:
                    ax.plot(*q.T, solid_capstyle="round", solid_joinstyle="round", **style)
    tar = c["target"]
    if tar["show"]:
        for color, width in (
            (tar["outline"], tar["width"] + 2 * tar["halo"]),
            (tar["color"], tar["width"]),
        ):
            if d.get(f"mark{j}"):
                ax.add_patch(
                    PathPatch(
                        path(d[f"mark{j}"]),
                        edgecolor=color,
                        linewidth=width,
                        facecolor="none",
                        joinstyle="round",
                        capstyle="round",
                        zorder=5,
                    )
                )
            elif len(d.get(f"roi{j}", [])):
                ax.plot(
                    *d[f"roi{j}"].T,
                    color=color,
                    lw=width,
                    solid_capstyle="round",
                    solid_joinstyle="round",
                    zorder=5,
                )


def figure(d, c, palette=None):
    key = palette or c["palette"]
    colors = cmap(key)
    norm = Normalize(*d["range"], clip=True)
    if "tiles" in d:
        return sheet(d, c, key, colors, norm)
    opt = c["layout"]
    target = c["target"]
    roi = c["kind"] == "roi"
    views = d["views"]
    ncol = len(views)
    n = len(d["rows"])
    extra = 40 if opt["legend"] and ncol < 3 else 0
    bar = opt["bar_mm"] is not None
    W = 58 + 425 * ncol + (154 if opt["colorbar"] else 18)
    H = 118 + extra + 350 * n + (52 if bar else 0) + 43
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100, facecolor=opt["background"])

    def text(x, y, s, sz=18, bold=False, align="left", color=INK, limit=None, rot=0):
        t = fig.text(
            x / W,
            1 - y / H,
            str(s),
            fontsize=sz * 0.72 * opt["font_scale"],
            ha=align,
            va="center",
            fontweight="bold" if bold else "normal",
            rotation=rot,
            color=color,
            parse_math=False,
        )
        if limit:
            ext = t.get_window_extent(fig.canvas.get_renderer())
            actual = ext.height if rot else ext.width
            if actual > limit:
                t.set_fontsize(t.get_fontsize() * limit / actual)

    def line(x, y, dx, dy, color, lw):
        fig.add_artist(
            Line2D(
                [x / W, (x + dx) / W],
                [1 - y / H, 1 - (y + dy) / H],
                transform=fig.transFigure,
                color=color,
                lw=lw,
                solid_capstyle="butt",
            )
        )

    def rect(x, y, w, h, face, edge, lw):
        fig.add_artist(
            Rectangle(
                (x / W, 1 - (y + h) / H),
                w / W,
                h / H,
                transform=fig.transFigure,
                facecolor=face,
                edgecolor=edge,
                lw=lw,
            )
        )

    def axes(x, y, w, h):
        ax = fig.add_axes([x / W, 1 - (y + h) / H, w / W, h / H])
        ax.set_axis_off()
        return ax

    legend = []
    if opt["legend"]:
        if target["show"]:
            legend.append(("target", target["name"]))
        if roi and any(-1 in d[f"parcel{j}"] for j in views):
            legend.append(("unassigned", "Unassigned"))
        if roi and min(d["coverage"]) < d["n_parcels"]:
            legend.append(("missing", "Missing"))
        if c["boundary"] != "none" and c["line"]["alpha"]:
            name = (
                c.get("custom", {}).get("name", "Frontal TI ≥ 0.25 V/m")
                if c["boundary"] == "custom"
                else BOUND[c["boundary"]]
            )
            legend.append(("line", name))
    limit = W - 84 if extra or not legend else W - 74 - 204 * len(legend)
    text(39, 34, c["title"], 26, True, limit=limit - 143)
    pname = PALETTES.get(key, {"name": "Balance"})["name"]
    text(39 + limit - 122, 34, pname, 19, True, color=colors(0.77), limit=119)
    if legend:
        stride = (W - 64) / len(legend) if extra else 204
        for idx, (kind, label) in enumerate(legend):
            x = 33 + idx * stride if extra else W - 32 - (len(legend) - idx) * stride
            y = 74 if extra else 34
            if kind == "line":
                rect(x, y - 9, 27, 18, "#bfc2c0", "none", 0)
                line(x, y, 27, 0, c["line"]["color"], 1.1)
            elif kind == "target":
                for col, w in [(target["outline"], 2.9), (target["color"], 1.54)]:
                    rect(x, y - 8, 26, 16, "none", col, w)
            else:
                rect(x, y - 9, 26, 18, opt[kind], "#b8bdbb", 0.45)
            text(x + 35, y, label, 16.8, limit=stride - 43)
    line(39, 65 + extra, W - 78, 0, "#d5d9d6", 0.68)
    for row, name in enumerate(d["rows"]):
        text(26, 290 + extra + 350 * row, name, 21, True, "center", limit=290, rot=90)
    sizes = [np.array(d[f"box{j}"]) for j in views]
    scales = [
        min(383 / max(1e-9, b[1, 0] - b[0, 0]), 303 / max(1e-9, b[1, 1] - b[0, 1])) for b in sizes
    ]
    if opt["scale"] == "shared":
        scales = [min(scales)] * len(views)
    for idx, (j, box, scale) in enumerate(zip(views, sizes, scales)):
        axis = PLANES[j][0]
        cx = 258 + 425 * idx
        low, high = box
        w, h = (high - low) * scale
        flip = (
            j == 0
            if opt["orientation"] == "reference"
            else j != 2 and opt["orientation"] == "radiological"
        )
        label = NAMES[j]
        if opt["coordinates"]:
            label += (
                "    "
                + "XYZ"[axis]
                + " = "
                + format(d["xyz"][axis], "+.5g").replace("-", "−")
                + " mm"
            )
        text(cx, 96 + extra, label, 20.8, True, "center", limit=378)
        if opt["directions"]:
            letters = "PA" if j == 2 else "RL" if flip else "LR"
            for x, s in zip((cx - 193, cx + 193), letters):
                text(x, 134 + extra, s, 16.5, True, "center")
        for row, ch in enumerate(d["channels"]):
            cy = 290 + extra + 350 * row
            ax = axes(cx - w / 2 - 2, cy - h / 2 - 2, w + 4, h + 4)
            panel(ax, d, c, j, ch, colors, norm)
            ax.set_xlim(low[0] - 2 / scale, high[0] + 2 / scale)
            ax.set_ylim(low[1] - 2 / scale, high[1] + 2 / scale)
            if flip:
                ax.invert_xaxis()
            ax.set_aspect("equal", adjustable="box")
        if bar:
            mm = opt["bar_mm"]
            if mm == "auto":
                mm = max(
                    [x for x in [0.01, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20] if x * scale <= 145]
                    or [90 / scale]
                )
            if mm * scale > 307:
                raise ValueError("Scale bar too long. Use layout.bar_mm=auto.")
            x = cx - (mm * scale + 57) / 2
            line(x, H - 72, mm * scale, 0, INK, 1.8)
            text(x + mm * scale + 10, H - 72, f"{mm:.4g} mm", 16.7, limit=99)
    if opt["colorbar"]:
        x = W - 125
        y = 132 + extra
        h = 292
        text(x + 15, 96 + extra, c["unit"], 18.5, True, "center", limit=104)
        ax = axes(x, y, 22, h)
        ax.imshow(
            np.linspace(0, 1, 1025)[:, None],
            cmap=colors,
            origin="lower",
            aspect="auto",
            interpolation="nearest",
            vmin=0,
            vmax=1,
        )
        count = 5 if key == "balance" or np.isclose(c["vmax"], 0.32) else 4
        if c.get("species") == "macaque" and key != "balance" and np.isclose(c["vmax"], 0.5):
            count = 6
        for tick in np.linspace(*d["range"], count):
            pos = y + h * (1 - norm(tick))
            line(x + 22, pos, 4, 0, INK, 0.7)
            mark = (
                "≥"
                if np.isclose(tick, d["range"][1], atol=0) and d["limits"][1] > d["range"][1]
                else ""
            )
            if tick == d["range"][0] and d["limits"][0] < tick:
                mark = "≤"
            text(x + 32, pos, mark + f"{tick:.4g}".replace("-", "−"), 16.5, limit=83)
        if (
            roi
            and n > 1
            and target["show"]
            and not target.get("path")
            and len(target.get("labels", [])) == 1
        ):
            label = target["labels"][0]
            line(W - 149, 492 + extra, 128, 0, "#bec6c3", 0.85)
            text(W - 149, 522 + extra, target["name"], 18, True, limit=132)
            for r, title in enumerate(d["rows"]):
                v = d["values"][r][label]
                text(W - 149, 577 + extra + 72 * r, title, 16, color=MUTED, limit=126)
                text(
                    W - 149,
                    604 + extra + 72 * r,
                    "NA" if v is None else f"{v:.3g} {c['unit']}",
                    18,
                    True,
                    limit=128,
                )
    style = STYLE[c["style"]]
    if c["style"] == "voxel":
        style = f"{c['voxel_mm']:g} mm voxels" + (" · ROI" if roi else "")
    scope = {"all": "All", "wm": "WM", "gm": "GM"}[c.get("scope", "all")]
    note = c["note"] or (
        ("Mean per 3D ROI   ·   " + scope)
        if roi and "rows" in c
        else "One value per parcel"
        if roi
        else ""
    )
    caption = "   ·   ".join(x for x in [c["caption"], style] if x)
    text(39, H - 25, caption, 15.5, color=MUTED, limit=(W - 95) * (0.54 if note else 1))
    if note:
        text(W - 39, H - 25, note, 15.5, align="right", color=MUTED, limit=(W - 95) * 0.44)
    return fig


def sheet(d, c, key, colors, norm):
    """Parallel sections in a single world-space box. Keep all slice scales identical."""
    opt = c["layout"]
    tiles = d["tiles"]
    j = d["views"][0]
    cols = min(opt["grid_cols"], len(tiles))
    rows = (len(tiles) + cols - 1) // cols
    ch = opt["sheet_row"] - 1
    axis = "XYZ"[PLANES[j][0]]
    boxes = np.array([t[f"box{j}"] for t in tiles])
    low = boxes[:, 0].min(0)
    high = boxes[:, 1].max(0)
    flip = (
        j == 0
        if opt["orientation"] == "reference"
        else j != 2 and opt["orientation"] == "radiological"
    )
    letters = "PA" if j == 2 else "RL" if flip else "LR"
    scale = min(285 / (high - low))
    w, h = scale * (high - low)
    W = max(605, 350 * cols + 60)
    H = 146 + 343 * rows + 60
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100, facecolor=opt["background"])

    def label(x, y, s, px=18, bold=False, align="left", limit=None, color=INK):
        t = fig.text(
            x / W,
            1 - y / H,
            s,
            fontsize=px * 0.72 * opt["font_scale"],
            ha=align,
            va="center",
            fontweight="bold" if bold else "normal",
            color=color,
            parse_math=False,
        )
        if limit:
            width = t.get_window_extent(fig.canvas.get_renderer()).width
            if width > limit:
                t.set_fontsize(t.get_fontsize() * limit / width)

    def line(x, y, length, color=INK, width=1.4):
        fig.add_artist(
            Line2D(
                [x / W, (x + length) / W],
                [1 - y / H] * 2,
                lw=width,
                color=color,
                transform=fig.transFigure,
                solid_capstyle="butt",
            )
        )

    pname = PALETTES.get(key, {"name": "Balance"})["name"]
    label(37, 35, c["title"] + "    /    " + d["rows"][ch], 26, True, limit=W * 0.52)
    label(
        37,
        79,
        f"{NAMES[j]}    ·    {pname}    ·    {len(tiles)} sections",
        18,
        limit=W * 0.48,
        color=MUTED,
    )
    if opt["colorbar"]:
        width = min(W * 0.267, 420)
        start = W - 61 - width
        label(start - 14, 44, c["unit"], 15, True, "right", limit=W * 0.09)
        bar = fig.add_axes([start / W, 1 - 53 / H, width / W, 16 / H])
        bar.imshow(
            np.linspace(0, 1, 1025)[None, :],
            cmap=colors,
            origin="lower",
            aspect="auto",
            interpolation="nearest",
            vmin=0,
            vmax=1,
        )
        bar.set_axis_off()
        for val in np.linspace(*d["range"], 5 if key == "balance" or W > 995 else 3):
            label(
                start + width * norm(val),
                72,
                format(val, ".3g").replace("-", "−"),
                14,
                align="center",
                limit=60,
            )
    line(37, 107, W - 74, "#d5d9d6", 0.7)
    for i, t in enumerate(tiles):
        col = i % cols
        row = i // cols
        cx = 30 + (W - 60) * (col + 0.5) / cols
        cy = 293 + 343 * row
        if opt["coordinates"]:
            label(
                cx,
                cy - 157,
                f"{axis} = {opt['cuts'][i]:+g} mm".replace("-", "−"),
                18,
                True,
                "center",
            )
        if opt["directions"]:
            for x, s in zip([cx - 148, cx + 148], letters):
                label(x, cy - 134, s, 15, True, "center")
        ax = fig.add_axes(
            [(cx - w / 2 - 2) / W, 1 - (cy + h / 2 + 2) / H, (w + 4) / W, (h + 4) / H]
        )
        ax.set_axis_off()
        panel(ax, t, c, j, ch, colors, norm)
        ax.set_xlim(low[0] - 2 / scale, high[0] + 2 / scale)
        ax.set_ylim(low[1] - 2 / scale, high[1] + 2 / scale)
        if flip:
            ax.invert_xaxis()
        ax.set_aspect("equal")
    line(37, H - 80, W - 74, "#d5d9d6", 0.7)
    label(
        37,
        H - 52,
        f"{len(d['seen_ids'])} / {d['n_parcels']} parcels in view    ·    {d['coverage'][ch]} valid values",
        16,
        limit=W * 0.52,
        color=MUTED,
    )
    data = [c["caption"], c["note"] or (c["scope"].upper() + " tissue" if "rows" in c else "")]
    label(37, H - 23, "   ·   ".join(v for v in data if v), 14, limit=W - 74, color=MUTED)
    if opt["legend"] and c["target"]["show"]:
        label(W * 0.605, H - 52, c["target"]["name"], 16, True, limit=W * 0.14)
        for co, lw in ((c["target"]["outline"], 3.4), (c["target"]["color"], 1.8)):
            line(W * 0.605 - 24, H - 52, 19, co, lw)
    if opt["bar_mm"] is not None:
        mm = opt["bar_mm"]
        if mm == "auto":
            mm = max(
                [
                    x
                    for x in [0.01, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 40]
                    if x * scale < min(126, W * 0.11)
                ]
                or [W * 0.07 / scale]
            )
        if mm * scale > W * 0.23 - 90:
            raise ValueError("Scale bar too long for sheet. Use auto.")
        line(W - 94 - mm * scale, H - 52, mm * scale, INK, 1.9)
        label(W - 85, H - 52, f"{mm:.4g} mm", 16, limit=77)
    return fig
