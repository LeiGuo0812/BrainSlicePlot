"""NMT-space assets and examples. Species controls presentation, never registration."""

import csv
from pathlib import Path

LABELS = Path(__file__).resolve().parents[2] / "assets" / "macaque" / "charm6.tsv"

ASSETS = {
    "@nmt-tissue": "macaque/nmt-tissue.nii.gz",
    "@charm6": "macaque/charm6.nii.gz",
    "@charm6-lr": "macaque/charm6-lr.nii.gz",
    "@macaque-mesh": "macaque/field.npz",
    "@macaque-tissue": "macaque/model-tissue.nii.gz",
    "@macaque-ti": "macaque/TI.nii.gz",
    "@macaque-tacs": "macaque/tACS.nii.gz",
}
EXAMPLES = ("macaque", "macaque-volume", "macaque-roi", "macaque-roi-gm")


def target_name(atlas, ids):
    """Look up the bundle's two numbering schemes only for its actual label maps."""
    if atlas not in ("@charm6", "@charm6-lr") or len(ids) != 1:
        return None
    split = atlas == "@charm6-lr"
    with LABELS.open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if int(row["roi_id" if split else "charm_id"]) == ids[0]:
                side = {"L": "Left", "R": "Right"}[row["hemisphere"]] if split else "Bilateral"
                name = row["abbreviation"].removeprefix("area_")
                return f"{side} {name}"
    raise ValueError(f"Unknown target ID {ids[0]} for {atlas}. See macaque/charm6.tsv.")


def example(name):
    """Use ordinary public input formats so the same settings work with individual data."""
    roi = name in ("macaque-roi", "macaque-roi-gm")
    mesh = name == "macaque"
    c = dict(
        species="macaque",
        kind="roi" if roi else "mesh" if mesh else "volume",
        atlas="@charm6-lr",
        xyz=[-8.25, 30.875, 17.125],
        unit="V/m",
        vmax=0.5 if roi else 0.60,
        style="parcel" if roi else "fem" if mesh else "voxel",
        boundary="atlas" if roi else "tissue",
        target={"labels": [1032]},
        title="CHARM 6   /   Regional means"
        if roi
        else "Orthogonal sections through left area 13m",
        caption="Macaque   ·   NMT v2.0 symmetric   ·   CHARM 6",
        note="Illustrative FEM   ·   Simplified head model",
        layout={"bar_mm": 10},
    )
    if mesh:
        c["mesh"] = "@macaque-mesh"
        c["rows"] = [
            {"label": "TI  ·  4 electrodes", "field": "TI"},
            {"label": "tACS  ·  4 electrodes", "field": "tACS"},
        ]
    else:
        c["tissue"] = "@macaque-tissue"
        c["rows"] = [
            {"label": "TI" if roi else "TI  ·  4 electrodes", "path": "@macaque-ti"},
            {"label": "tACS" if roi else "tACS  ·  4 electrodes", "path": "@macaque-tacs"},
        ]
        if roi:
            gm = name.endswith("-gm")
            c["scope"] = "gm" if gm else "all"
            c["note"] = "Illustrative FEM   ·   3D means   ·   " + ("GM only" if gm else "GM + WM")
    return c
