"""Normalize all plot options. Resolve data paths from the JSON, never from a previous session."""

from pathlib import Path
from copy import deepcopy
import os
import numpy as np
from matplotlib.colors import to_rgb
from .colors import ROOT, PALETTES
from . import regions, readers, macaque
from .lines import setup_overlay, verify_overlap
from .geometry import NAMES

ASSETS = {
    **macaque.ASSETS,
    "@bn246": "BN_Atlas_246_1mm.nii.gz",
    "@tissue": "MNI152_tissue_1mm.nii.gz",
    "@means": "demo/means.csv",
}
PLANES = [x.lower() for x in NAMES]
EXAMPLES = {"field", "example", "roi", "roi-gm", *macaque.EXAMPLES}
TOP = set(
    "species kind rows xyz unit title caption note palette style boundary target line layout tags tissue mask mesh tag_field atlas table columns custom scope id_column vmax voxel_mm exact dpi formats montage".split()
)
LINE = {
    "tissue": ("#514b46", 0.37, 0.64),
    "atlas": ("#514b46", 0.46, 0.70),
    "custom": ("#514b46", 0.56, 0.85),
    "shared": ("#514b46", 0.46, 0.70),
    "none": ("#514b46", 0.46, 0.70),
}
LIGHT = ("#f7f7f4", 0.35, 0.28)
LAYOUT = dict(
    planes=PLANES,
    orientation="reference",
    scale="fit",
    bar_mm="auto",
    directions=True,
    colorbar=True,
    legend=True,
    coordinates=True,
    background="#ffffff",
    unassigned="#e6e7e5",
    missing="#aaa9af",
    font_scale=1.0,
    cuts=[],
    grid_cols=4,
    sheet_row=1,
)


def options(x, allowed, where):
    if not isinstance(x, dict):
        raise ValueError(f"{where} must be a JSON object.")
    extra = set(x) - set(allowed)
    if extra:
        raise ValueError(f"Unknown {where} setting(s): {sorted(extra)}")


def choose(x, choices, name):
    if x not in choices:
        raise ValueError(f"Invalid {name}: {x!r}. Choose from {list(choices)}.")
    return x


def real(x, name, lo=0, hi=np.inf, allow_zero=False):
    if (
        isinstance(x, bool)
        or not isinstance(x, (int, float))
        or not np.isfinite(x)
        or x < lo
        or x > hi
        or (x == 0 and not allow_zero)
    ):
        raise ValueError(f"Invalid {name} = {x!r}")
    return float(x)


def text(x, name):
    if not isinstance(x, str) or not x.strip():
        raise ValueError(f"{name} must be nonempty text.")
    return x


def ids(xs):
    if (
        not isinstance(xs, list)
        or not xs
        or not all(type(x) == int and x > 0 for x in xs)
        or len(xs) != len(set(xs))
    ):
        raise ValueError("Label IDs must be a list of distinct positive integers.")


def demo(name, species=None):
    choose(name, EXAMPLES, "demo")
    if species == "macaque":
        name = {"field": "macaque", "roi": "macaque-roi", "roi-gm": "macaque-roi-gm"}.get(
            name, name
        )
        if name == "example":
            raise ValueError("This second montage is human only. Choose --demo macaque.")
    if name in macaque.EXAMPLES:
        if species == "human":
            raise ValueError("A macaque demo cannot use --species human.")
        return macaque.example(name)
    if name in ("field", "example"):
        return {"kind": "demo", "montage": "frontal" if name == "field" else "example"}
    gm = name == "roi-gm"
    return dict(
        kind="roi",
        atlas="@bn246",
        tissue="@tissue",
        table="@means",
        unit="V/m",
        vmax=0.32,
        columns=["ti_gm_mean", "tacs_gm_mean"] if gm else ["ti_mean", "tacs_mean"],
        xyz=[-10, 18, -19],
        target={"labels": [49], "name": "A13 · L  (#49)"},
        title="BN246   /   ROI means",
        caption="MNI152   ·   Fp1–FT8 and Fp2–FT7   ·   1 mA per pair",
        note="GM only   ·   245 / 246   ·   #233 missing"
        if gm
        else "Full 3D means   ·   GM + WM   ·   246 / 246",
    )


def normalize(config):
    c = deepcopy(config)
    options(c, TOP, "project")
    kind = choose(c.get("kind"), ("roi", "volume", "mesh", "demo"), "kind")
    parcel = kind == "roi"
    cached = kind == "demo"
    if cached:
        if set(c) & set("table mask tissue rows mesh".split()):
            raise ValueError("The field demo uses cached data.")
        choose(c.setdefault("montage", "frontal"), ("frontal", "example"), "montage")
        if c.get("xyz", [-10, 18, -19]) != [-10, 18, -19] or c.get("voxel_mm", 1) != 1:
            raise ValueError("Cached cuts are fixed. Use a volume or mesh for other coordinates.")
        c.setdefault("xyz", [-10, 18, -19])
        c.setdefault("vmax", 0.45)
        c.setdefault("unit", "V/m")
        if c["unit"] != "V/m":
            raise ValueError("Demo measurements are V/m.")
        c.setdefault("title", "Orthogonal sections through left area 13")
        pairs = "Fp1–FT8 and Fp2–FT7" if c["montage"] == "frontal" else "F5–P5 and F6–P6"
        c.setdefault("caption", "MNI152   ·   " + pairs + "   ·   1 mA per pair")
        c.setdefault("note", "TI maximum envelope   ·   tACS in-phase magnitude")
    if not cached and "montage" in c:
        raise ValueError("montage is only for the cached demo.")
    if kind != "mesh" and ("mesh" in c or "tag_field" in c):
        raise ValueError("Use kind mesh for a mesh input.")
    if kind == "mesh" and ("tissue" in c or "mask" in c):
        raise ValueError("Use tags from the mesh for tissue.")
    if "mask" in c and "tissue" in c:
        raise ValueError("Provide either a mask or a tissue image.")
    if kind == "volume" and not ("mask" in c or "tissue" in c):
        raise ValueError("A tissue image or mask is required. Zero is a valid measurement.")
    if parcel:
        if "atlas" not in c:
            raise ValueError("Specify an integer atlas path, @bn246, @charm6 or @charm6-lr.")
        if ("rows" in c) == ("table" in c):
            raise ValueError("Specify an ROI table OR rows of aligned scalar volumes.")
        choose(c.setdefault("scope", "all"), ("all", "gm", "wm"), "scope")
        if "table" in c:
            if c["scope"] != "all":
                raise ValueError(
                    "Cannot recompute tissue means from an existing table. Use volume rows."
                )
            c.setdefault("id_column", "roi_id")
    elif set(c) & {"scope", "table"}:
        raise ValueError("Tables and ROI scope require kind roi.")
    if "table" not in c and ("id_column" in c or "columns" in c):
        raise ValueError("columns and id_column require a table.")
    if not cached and "table" not in c:
        rows = c.get("rows")
        if not isinstance(rows, list) or not 1 <= len(rows) <= 6:
            raise ValueError("Provide 1 to 6 labeled rows.")
        for r in rows:
            options(r, ["label", "mesh", "field"] if kind == "mesh" else ["label", "path"], "row")
            text(r.get("label"), "row label")
            if kind == "mesh":
                text(r.get("field"), "cell field")
                text(r.get("mesh", c.get("mesh")), "mesh")
            else:
                text(r.get("path"), "row path")
        if len({r["label"] for r in rows}) != len(rows):
            raise ValueError("Use distinct row names.")
        if kind == "mesh" and "mesh" not in c:
            c["mesh"] = rows[0]["mesh"]
    ids(c.setdefault("tags", [1, 2]))
    if len(c["tags"]) != 2:
        raise ValueError("tags order: [white matter, gray matter].")
    if not parcel or c.get("xyz") is not None:
        x = c.get("xyz")
        if (
            not isinstance(x, list)
            or len(x) != 3
            or not all(type(y) in (float, int) and np.isfinite(y) for y in x)
        ):
            raise ValueError("xyz needs three finite RAS world coordinates in mm.")
    fields = {
        r.get("mesh", c.get("mesh")) if kind == "mesh" else r.get("path") for r in c.get("rows", [])
    }
    bundled_fields = fields & {"@macaque-ti", "@macaque-tacs", "@macaque-mesh"}
    c.setdefault("unit", "V/m" if bundled_fields else "a.u.")
    text(c["unit"], "unit")
    c.setdefault(
        "title",
        ("Regional means" if "rows" in c else "Regional values")
        if parcel
        else "Orthogonal sections",
    )
    c.setdefault("caption", "")
    c.setdefault("note", "")
    for k in ("title", "caption", "note"):
        if not isinstance(c[k], str):
            raise ValueError(k + " must be text.")
    if c.get("vmax") is not None:
        real(c["vmax"], "vmax")
    if type(c.setdefault("exact", False)) != bool:
        raise ValueError("exact must be a boolean.")
    if type(c.setdefault("dpi", 300)) != int or not 60 <= c["dpi"] <= 800:
        raise ValueError("DPI must be 60 to 800.")
    fmts = c.setdefault("formats", ["png", "pdf"])
    if (
        not isinstance(fmts, list)
        or not fmts
        or not set(fmts) <= {"png", "pdf", "svg", "html"}
        or len(fmts) != len(set(fmts))
    ):
        raise ValueError("formats must list distinct png, pdf, svg or html.")
    choose(
        c.setdefault("palette", "rocket" if parcel else "warm"), [*PALETTES, "balance"], "palette"
    )
    choose(
        c.setdefault("style", "parcel" if parcel else "smooth"),
        ["parcel", "voxel"]
        if parcel
        else (["voxel", "smooth"] if kind == "volume" else ["fem", "voxel", "smooth"]),
        "style for " + kind,
    )
    if parcel and c["style"] == "voxel":
        c["exact"] = True
    has_tissue = kind in ("mesh", "demo") or "tissue" in c
    bound = choose(
        c.setdefault(
            "boundary", "atlas" if cached or "atlas" in c else "tissue" if has_tissue else "none"
        ),
        LINE,
        "boundary",
    )
    if bound == "tissue" and not has_tissue:
        raise ValueError("Tissue lines need a segmented image or tagged mesh.")
    if bound in ("atlas", "shared") and not (cached or "atlas" in c):
        raise ValueError("Atlas boundaries need an atlas.")
    if bound == "custom" and "custom" not in c and not cached:
        if bundled_fields:
            c["custom"] = {"path": "@macaque-ti", "threshold": 0.25, "name": "TI ≥ 0.25 V/m"}
        else:
            raise ValueError("Set the custom boundary path.")
    line = c.setdefault("line", {})
    options(line, ["color", "width", "alpha"], "line")
    color, lw, alpha = LIGHT if parcel else LINE[bound]
    to_rgb(line.setdefault("color", color))
    real(line.setdefault("width", lw), "line width", hi=12)
    real(line.setdefault("alpha", alpha), "alpha", hi=1, allow_zero=True)
    for key in ["target", "custom"]:
        if key == "target":
            q = c.setdefault(key, {})
            options(
                q,
                [
                    "path",
                    "show",
                    "labels",
                    "name",
                    "color",
                    "outline",
                    "width",
                    "halo",
                    "threshold",
                    "spacing",
                ],
                key,
            )
            if type(q.setdefault("show", cached or "labels" in q or "path" in q)) != bool:
                raise ValueError("target.show must be boolean.")
            to_rgb(q.setdefault("color", "#04d6d6"))
            to_rgb(q.setdefault("outline", "#163334"))
            real(q.setdefault("width", 1.23 if parcel else 1.3), "target.width", hi=12)
            real(q.setdefault("halo", 0.52), "target.halo", hi=6, allow_zero=True)
            if q["show"] and not ("path" in q or "labels" in q or cached):
                raise ValueError("Give target.labels on the atlas or a separate target.path.")
            if "labels" in q and not ("path" in q or "atlas" in c):
                if cached:
                    c["atlas"] = "@bn246"
                else:
                    raise ValueError("target.labels needs atlas or target.path")
            if "labels" in q:
                ids(q["labels"])
            default_name = (
                "Left A13 (GM)" if cached and not ("path" in q or "labels" in q) else "ROI"
            )
            if "labels" in q:
                default_name = "ROI " + ", ".join("#" + str(v) for v in q["labels"])
                if "path" not in q:
                    default_name = macaque.target_name(c.get("atlas"), q["labels"]) or default_name
            q.setdefault("name", default_name)
        elif key in c:
            if isinstance(c[key], str):
                c[key] = {"path": c[key]}
            q = c[key]
            options(q, ["path", "labels", "name", "threshold", "spacing"], key)
            text(q.get("path"), "custom path")
            q.setdefault("name", "Custom boundary")
        else:
            continue
        text(q["name"], key + ".name")
        if "labels" in q:
            ids(q["labels"])
        if "spacing" in q:
            real(q["spacing"], "spacing")
        if "threshold" in q:
            if "labels" in q or "path" not in q:
                raise ValueError("A threshold needs a path and excludes labels.")
            real(q["threshold"], "threshold", lo=-np.inf, allow_zero=True)
    # Resolve species after processing nested paths, including custom masks and targets.
    # Never apply a standard-space transform or silently attach an atlas to a subject.
    refs = {text(obj[key], key) for obj, key in path_items(c)} & ASSETS.keys()
    monkey = refs & macaque.ASSETS.keys()
    human = refs - monkey
    species = choose(
        c.setdefault("species", "macaque" if monkey else "human"), ("human", "macaque"), "species"
    )
    if (species == "human" and monkey) or (species == "macaque" and (human or cached)):
        raise ValueError("Incompatible species and built-in data. Do not mix MNI152 and NMT.")
    if c.get("tissue") in ("@nmt-tissue", "@macaque-tissue") and c["tags"] != [1, 2]:
        raise ValueError("The bundled macaque tissues use [1, 2] for WM and GM.")
    if bundled_fields:
        if c["unit"] != "V/m":
            raise ValueError("Macaque example fields use V/m.")
        if "@macaque-mesh" in bundled_fields and c["tags"] != [1, 2]:
            raise ValueError("The bundled macaque mesh uses [1, 2] for WM and GM.")
        if (
            bundled_fields & {"@macaque-ti", "@macaque-tacs"}
            and c.get("tissue") != "@macaque-tissue"
        ):
            raise ValueError("Use @macaque-tissue with the bundled macaque volumes.")
    real(c.setdefault("voxel_mm", 0.5 if species == "macaque" else 1), "voxel_mm")
    opt = c.setdefault("layout", {})
    options(opt, LAYOUT, "layout")
    for k, v in LAYOUT.items():
        opt.setdefault(k, v)
    views = opt["planes"]
    if (
        not isinstance(views, list)
        or not views
        or not set(views) <= set(PLANES)
        or len(set(views)) != len(views)
    ):
        raise ValueError(f"Choose one to three unique planes in order from {PLANES}.")
    if not isinstance(opt["cuts"], list):
        raise ValueError("layout.cuts must be an array.")
    if opt["cuts"]:
        if not parcel or len(views) != 1:
            raise ValueError("layout.cuts needs ROI mode and exactly one plane.")
        if (
            not isinstance(opt["cuts"], list)
            or len(opt["cuts"]) > 24
            or len(set(opt["cuts"])) != len(opt["cuts"])
        ):
            raise ValueError("Supply up to 24 distinct coordinates for layout.cuts.")
        for v in opt["cuts"]:
            real(v, "cut", lo=-np.inf, allow_zero=True)
        if type(opt["grid_cols"]) != int or not 1 <= opt["grid_cols"] <= 6:
            raise ValueError("Use 1–6 grid columns.")
        if type(opt["sheet_row"]) != int or opt["sheet_row"] < 1:
            raise ValueError("sheet_row is one-based.")
        if c["target"]["show"] and c["target"].get("path"):
            raise ValueError("For a multi-cut ROI sheet use target.labels or hide the target.")
        if bound == "custom":
            raise ValueError("Use atlas, shared, tissue or none on a multi-cut ROI sheet.")
    choose(opt["orientation"], ["reference", "neurological", "radiological"], "orientation")
    choose(opt["scale"], ["fit", "shared"], "scale")
    for key in ("directions", "legend", "colorbar", "coordinates"):
        if type(opt[key]) != bool:
            raise ValueError(key + " must be boolean.")
    if opt["bar_mm"] not in ["auto", None]:
        real(opt["bar_mm"], "bar_mm")
    for name in ["background", "missing", "unassigned"]:
        to_rgb(opt[name])
    real(opt["font_scale"], "font_scale", 0.6, 1.5)
    return c


def path_items(c):
    for obj in [c, c.get("target", {}), c.get("custom", {}), *c.get("rows", [])]:
        for k in ("path", "atlas", "mesh", "table", "tissue", "mask"):
            if k in obj:
                yield obj, k


def resolve(c, base):
    result = deepcopy(c)
    inputs = {}
    for obj, k in path_items(result):
        item = text(obj[k], k)
        p = (ROOT / ASSETS[item] if item in ASSETS else base / Path(item).expanduser()).resolve()
        if not p.is_file():
            raise FileNotFoundError(str(p))
        inputs[item] = p
        obj[k] = p
    return result, inputs


def portable_paths(c, base, dest):
    result = deepcopy(c)
    for obj, k in path_items(result):
        item = obj[k]
        if item in ASSETS:
            continue
        p = (base / Path(item).expanduser()).resolve()
        try:
            obj[k] = Path(os.path.relpath(p, dest)).as_posix()
        except ValueError:
            obj[k] = str(p)
    return result


def prepare(c, base):
    q, inputs = resolve(c, base)
    d = {
        "views": [PLANES.index(x) for x in c["layout"]["planes"]],
        "xyz": np.asarray(c["xyz"], "f8") if c.get("xyz") is not None else None,
        "boundaries": {},
        "messages": [],
    }
    for key in ("species", "style", "voxel_mm", "exact", "boundary", "tags"):
        d[key] = c[key]
    if any(name in macaque.ASSETS for name in inputs):
        d["space"] = "NMT v2.0 symmetric"
    if any(name.startswith("@macaque-") for name in inputs):
        d["messages"].append("Illustrative FEM on a simplified macaque head model.")
    k = c["kind"]
    if k == "demo":
        d["montage"] = c["montage"]
        readers.demo(d)
        d["limits"] = []
        for j in d["views"]:
            for v in (1, 2):
                data = d[f"p{j}t{v}_cell"][:, d["channels"]]
                d["limits"].extend([float(data.min()), float(data.max())])
    elif k == "roi":
        regions.prepare(d, q)
        if c.get("table") == "@means":
            for i, name in enumerate(d["rows"]):
                if name in ("ti_mean", "ti_gm_mean", "tacs_mean", "tacs_gm_mean"):
                    d["rows"][i] = "TI" if name.startswith("ti_") else "tACS"
    else:
        d["rows"] = [r["label"] for r in c["rows"]]
        (readers.prepare_mesh if k == "mesh" else readers.prepare_volume)(d, q)
    b = c["boundary"]
    tar = q["target"]

    def add(role, spec):
        setup_overlay(d, role, spec)
        verify_overlap(d, role)

    if b in ("atlas", "shared") and k != "roi" and q.get("atlas"):
        add("atlas", {"path": q["atlas"]})
    if b == "custom" and "custom" in q:
        add("custom", q["custom"])
    if tar["show"] and ("path" in tar or (k != "roi" and "labels" in tar)):
        add("roi", {**tar, "path": tar.get("path", q.get("atlas"))})
    if "tiles" in d:
        idx = d["views"][0]
        if c["layout"]["sheet_row"] > len(d["rows"]):
            raise ValueError("Selected sheet row does not exist.")
        d["seen_ids"] = sorted({i for tile in d["tiles"] for i in tile[f"parcel{idx}"] if i > 0})
        if tar["show"]:
            d["visible"] = [
                v for v, tile in zip(c["layout"]["cuts"], d["tiles"]) if tile.get(f"mark{idx}")
            ]
            if not d["visible"]:
                raise ValueError(
                    "No requested sheet cuts intersect the target. Change cuts or use --no-target."
                )
        if b in ("shared", "tissue") and not any(
            len(tile[("gmwm" if b == "tissue" else "adjbrain") + str(idx)]) for tile in d["tiles"]
        ):
            raise ValueError("No selected boundaries on these cuts.")
    elif tar["show"]:
        visible = [
            PLANES[j] for j in d["views"] if len(d.get(f"mark{j}", [])) or len(d.get(f"roi{j}", []))
        ]
        if not visible:
            raise ValueError(
                "Selected target does not intersect any requested cut. Check xyz, registration or ID."
            )
        d["visible"] = visible
        if len(visible) < len(d["views"]):
            d["messages"].append("Target visible only on " + ", ".join(visible))
    if "tiles" not in d and b != "none" and not (k == "roi" and b == "atlas"):
        key = {"atlas": "outerbrain", "shared": "adjbrain", "custom": "custom", "tissue": "gmwm"}[b]
        if not any(
            len(d.get(key + str(j), [])) or b == "atlas" and len(d.get("adjbrain" + str(j), []))
            for j in d["views"]
        ):
            raise ValueError(f"No {b} boundaries found on these cuts.")
    lo, hi = min(d["limits"]), max(d["limits"])
    if lo < 0 and c["palette"] != "balance":
        raise ValueError("Signed values detected. Use balance for a symmetric zero-centered scale.")
    limit = c.get("vmax") or max(abs(lo), abs(hi)) or 1.0
    c["vmax"] = float(limit)
    c["xyz"] = [float(x) for x in d["xyz"]]
    d["range"] = [-limit if c["palette"] == "balance" else 0.0, limit]
    d["limits"] = [lo, hi]
    if max(abs(lo), abs(hi)) > limit:
        d["messages"].append(
            "Input range exceeds the display scale. Colors saturate, source values are unchanged."
        )
    if k == "roi" and any(v != d["n_parcels"] for v in d["coverage"]):
        d["messages"].append(
            "Missing regions use the missing color, not the zero end of the scale."
        )
    return d, inputs
