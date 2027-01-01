"""Parcel statistics on the 3-D grid, discrete geometry only on the requested planes."""

import csv
import numpy as np
from nibabel.affines import apply_affine
from .lines import read_img, edges, combine, labels_at
from .geometry import PLANES, plane_matrix, grid
from .contours import polygons


def integer_map(img):
    a = np.asanyarray(img.dataobj)
    if (
        not np.isfinite(a).all()
        or a.min() < 0
        or a.max() > 2147483647
        or not np.array_equal(a, np.rint(a))
    ):
        raise ValueError("Use nonnegative integer labels. Background ID must be 0.")
    return a.astype("i4", copy=False)


def aligned(path, ref):
    f = read_img(path)
    if f.shape != ref.shape or not np.allclose(f.affine, ref.affine, rtol=0, atol=1e-5):
        raise ValueError(
            f"Grid mismatch for {path.name}. Align to the atlas before computing ROI statistics."
        )
    return f


def read_table(path, columns, valid_ids, key="roi_id"):
    with path.open(encoding="utf-8-sig", newline="") as fp:
        reader = csv.reader(fp, delimiter="\t" if path.suffix.lower() == ".tsv" else ",")
        header = [s.strip() for s in next(reader, [])]
        if key not in header or len(set(header)) != len(header) or not all(header):
            raise ValueError("Missing ID or duplicate/empty columns in ROI table.")
        cols = columns if columns is not None else [v for v in header if v != key]
        if (
            not isinstance(cols, list)
            or not 1 <= len(cols) <= 6
            or key in cols
            or not set(cols) <= set(header)
            or len(cols) != len(set(cols))
        ):
            raise ValueError("Select 1–6 distinct measure columns using columns (exclude the ID).")
        if set(cols) & {"roi_id", "n_grid_voxels"}:
            raise ValueError("Reserved ROI output column name.")
        out = {}
        for row in reader:
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(f"Wrong column count on line {reader.line_num}.")
            i = int(row[header.index(key)])
            if i not in valid_ids or i in out:
                raise ValueError(f"Unknown or duplicate parcel ID {i}.")
            vals = []
            for col in cols:
                v = row[header.index(col)].strip()
                x = None if v.lower() in ("", "na", "nan", "null") else float(v)
                if x is not None and not np.isfinite(x):
                    raise ValueError("Infinite values in ROI table.")
                vals.append(x)
            out[i] = vals
    return cols, out


def near_center(img, support):
    from scipy.ndimage import center_of_mass

    if not support.any():
        raise ValueError("No in-brain voxels in the requested region.")
    c = np.array(center_of_mass(support))
    r = np.rint(c).astype(int)
    if support[tuple(r)]:
        return apply_affine(img.affine, r)
    points = np.argwhere(support)
    dist = (points - c) @ img.affine[:3, :3].T
    return apply_affine(img.affine, points[np.argmin(np.einsum("ij,ij->i", dist, dist))])


def to_xy(rings, x, y, pitch):
    return [
        np.asarray(r).reshape(-1, 2) * (pitch / 20.0) + [x[0] - pitch / 2, y[0] - pitch / 2]
        for r in rings
    ]


def prepare(d, c):
    img = read_img(c["atlas"])
    a = integer_map(img)
    ids = np.unique(a)
    ids = ids[ids > 0].astype(int).tolist()
    if not ids:
        raise ValueError("No atlas labels.")
    if "tissue" in c:
        v = integer_map(aligned(c["tissue"], img))
        t = np.zeros(v.shape, "u1")
        for i, k in enumerate(c["tags"], 1):
            t[v == k] = i
            if not (t == i).any():
                raise ValueError(f"Tissue label {k} is absent.")
        del v
    elif "mask" in c:
        m = np.asanyarray(aligned(c["mask"], img).dataobj)
        if not np.isfinite(m).all():
            raise ValueError("Non-finite brain mask.")
        t = (m > 0).astype("u1")
    else:
        t = (a > 0).astype("u1")
    brain = t > 0
    scope = c["scope"]
    if scope != "all" and "tissue" not in c:
        raise ValueError("GM/WM selection needs tissue segmentation.")
    keep = (a > 0) & (brain if scope == "all" else t == {"gm": 2, "wm": 1}[scope])
    label_index = np.searchsorted(ids, a[keep])
    counts = np.bincount(label_index, minlength=len(ids))
    if not counts.any():
        raise ValueError("No atlas labels intersect selected tissue.")
    if "table" in c:
        cols, lut = read_table(c["table"], c.get("columns"), set(ids), c["id_column"])
    else:
        cols = [r["label"] for r in c["rows"]]
        lut = {i: [] for i in ids}
        for r in c["rows"]:
            f = aligned(r["path"], img)
            values = np.asarray(f.dataobj)[keep].astype("f8")
            if not np.isfinite(values).all():
                raise ValueError("Non-finite data in a selected ROI.")
            sums = np.bincount(label_index, weights=values, minlength=len(ids))
            for n, i in enumerate(ids):
                lut[i].append(float(sums[n] / counts[n]) if counts[n] else None)
    if set(cols) & {"roi_id", "n_grid_voxels"}:
        raise ValueError("Reserved ROI output column name.")
    d["table"] = []
    d["values"] = []
    for ch in range(len(cols)):
        vals = {i: lut.get(i, [None] * len(cols))[ch] for i in ids}
        if not any(x is not None for x in vals.values()):
            raise ValueError(f"Column {cols[ch]} has no finite measurements.")
        d["values"].append(vals)
    d["table"] = [["roi_id", "n_grid_voxels", *cols]]
    for n, i in enumerate(ids):
        d["table"].append([i, int(counts[n]), *[v[i] for v in d["values"]]])
    d.update(
        type="roi",
        rows=cols,
        channels=list(range(len(cols))),
        limits=[v for col in d["values"] for v in col.values() if v is not None],
        coverage=[sum(x is not None for x in col.values()) for col in d["values"]],
        n_parcels=len(ids),
    )
    tar = c["target"]
    local_ids = tar.get("labels", []) if not tar.get("path") and tar["show"] else []
    if not set(local_ids) <= set(ids):
        raise ValueError("Unknown target ID in atlas.")
    if c.get("xyz") is None:
        if tar["show"] and tar.get("path"):
            raise ValueError("Supply xyz for an external target.")
        auto = brain & np.isin(a, local_ids) if local_ids else brain
        d["xyz"] = near_center(img, auto)
    cuts = c["layout"]["cuts"]
    if cuts:
        d["tiles"] = []
        axis = PLANES[d["views"][0]][0]
        for cut in cuts:
            tile = {**d, "xyz": d["xyz"].copy()}
            tile.pop("tiles")
            tile["xyz"][axis] = cut
            render_planes(tile, c, img, a, t, local_ids)
            d["tiles"].append(tile)
        d["xyz"][axis] = cuts[0]
    else:
        render_planes(d, c, img, a, t, local_ids)


def render_planes(d, c, img, a, t, local_ids):
    bounds = np.array(np.meshgrid(*[(-0.5, n - 0.5) for n in a.shape])).reshape(3, -1).T
    w = apply_affine(img.affine, bounds)
    pitch = d["voxel_mm"]
    for j in d["views"]:
        k, u, v = PLANES[j]
        box = np.array([w.min(0)[[u, v]], w.max(0)[[u, v]]])
        x, y = grid(box, pitch, origin=img.affine[[u, v], 3])
        matrix = plane_matrix(img.affine, d["xyz"], j)
        tissue = labels_at(t, matrix, x, y)
        lab = labels_at(a, matrix, x, y)
        lab[tissue == 0] = 0
        lab[(lab == 0) & (tissue != 0)] = -1
        geom = polygons(lab.T, not d["exact"])
        if geom is None:
            raise ValueError("Empty ROI slice. Check xyz and voxel_mm.")
        paths = {int(i): to_xy(r, x, y, pitch) for i, r in geom["paths"].items()}
        d[f"parcel{j}"] = paths
        left, bottom, right, top = geom["box"]
        d[f"box{j}"] = (
            np.array([[x[left], y[bottom]], [x[right - 1], y[top - 1]]])
            + np.array([[-1], [1]]) * pitch / 2
        )
        d[f"mask{j}"] = tissue
        d[f"gridX{j}"] = x
        d[f"gridY{j}"] = y
        if d["boundary"] in ("tissue", "shared"):
            seg, pairs = edges(tissue if d["boundary"] == "tissue" else lab, x, y)
            key = "gmwm" if d["boundary"] == "tissue" else "adjbrain"
            d[key + str(j)] = combine(seg, pairs, pairs[:, 0] > 0, d["exact"])
        if len(local_ids) == 1:
            d[f"mark{j}"] = paths.get(local_ids[0], [])
        elif len(local_ids) > 1:
            union = polygons(np.isin(lab.T, local_ids).astype(int), not d["exact"])
            d[f"mark{j}"] = to_xy(union["paths"][1], x, y, pitch) if union else []
