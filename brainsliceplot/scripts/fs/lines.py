"""Gray overlays. Categorical images are always sampled with nearest neighbours."""

from pathlib import Path
import numpy as np
from .geometry import plane_matrix, grid, pack


def read_img(path):
    import nibabel as nib

    f = nib.load(str(path))
    if np.issubdtype(f.get_data_dtype(), np.complexfloating):
        raise ValueError("Supply real 3-D scalar data.")
    if len(f.shape) != 3:
        raise ValueError(f"{path} must be a 3-D image. Select a single scalar volume first.")
    if f.header.get_xyzt_units()[0] not in ("unknown", "mm"):
        raise ValueError("Inputs must use millimetres.")
    if not np.isfinite(f.affine).all() or abs(np.linalg.det(f.affine[:3, :3])) < 1e-12:
        raise ValueError(f"Invalid voxel-to-world affine in {path}")
    return f


def labels_at(plane, mat, x, y):
    from scipy.ndimage import map_coordinates

    xyz = (
        mat[:, 0, None, None] * x[None, :, None]
        + mat[:, 1, None, None] * y[None, None, :]
        + mat[:, 2, None, None]
    )
    return map_coordinates(plane, xyz, order=0, mode="grid-constant", cval=0.0, prefilter=False)


def edges(m, x, y):
    out = []
    for dim in (0, 1):
        a, b = (m[:-1, :], m[1:, :]) if dim == 0 else (m[:, :-1], m[:, 1:])
        i, j = np.where(a != b)
        pair = np.sort(np.column_stack((a[i, j], b[i, j])), axis=1)
        dx, dy = (x[1] - x[0]) / 2, (y[1] - y[0]) / 2
        ctr = np.column_stack((x[i] + (dim == 0) * dx, y[j] + (dim == 1) * dy))
        h = np.array([dx, 0]) if dim == 1 else np.array([0, dy])
        out.append((np.stack((ctr - h, ctr + h), axis=1), pair))
    return np.concatenate([a for a, _ in out]), np.concatenate([b for _, b in out])


def smooth_path(p):
    from scipy.ndimage import gaussian_filter1d

    closed = np.allclose(p[0], p[-1])
    if len(p) < 4:
        return p
    if closed:
        q = gaussian_filter1d(p[:-1], 1.0, axis=0, mode="wrap")
        q = np.vstack([q, q[:1]])
    else:
        q = gaussian_filter1d(p, 1.0, axis=0, mode="nearest")
        q[0] = p[0]
        q[-1] = p[-1]
    delta = q - p
    p = (
        p
        + delta * np.minimum(1.0, 0.7 / np.maximum(1.0e-10, np.linalg.norm(delta, axis=1)))[:, None]
    )
    for _ in range(2):
        a, b = p[:-1], p[1:]
        q = np.stack((0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b), 1).reshape(-1, 2)
        p = np.vstack([q, q[:1]]) if closed else np.vstack([p[:1], q, p[-1:]])
    return p


def combine(seg, pairs, keep, exact):
    import shapely as sh

    paths = []
    for pair in np.unique(pairs[keep], axis=0):
        runs = seg[keep & (pairs == pair).all(1)]
        if not len(runs):
            continue
        geom = sh.line_merge(sh.MultiLineString(list(runs)))
        for line in sh.get_parts(geom):
            p = np.asarray(line.coords)
            if len(p) > 1:
                paths.append(p if exact else smooth_path(p))
    return pack(paths)


def setup_overlay(d, role, info):
    """Allow a label image, a label subset, a binary mask, or a map threshold."""
    if isinstance(info, (str, Path)):
        info = {"path": str(info)}
    f = read_img(info["path"])
    a = np.asarray(f.dataobj)
    if not np.isfinite(a).all():
        raise ValueError("Overlay contains non-finite values.")
    if "labels" in info and "threshold" in info:
        raise ValueError("Use labels OR threshold.")
    if "threshold" in info:
        a = (a >= float(info["threshold"])).astype("i4")
    elif "labels" in info:
        ids = np.atleast_1d(info["labels"])
        if a.min() < 0 or not np.all(np.equal(a, np.rint(a))):
            raise ValueError("Select IDs only on integer label maps.")
        if not len(ids) or not np.all(ids > 0) or not np.all(ids == np.rint(ids)):
            raise ValueError("Supply positive integer label IDs.")
        a = np.isin(a, ids).astype("i4")
    else:
        if a.min() < 0 or not np.allclose(a, np.round(a), atol=1e-5, rtol=0):
            raise ValueError(
                "Supply an integer label map, binary mask, or set threshold for a continuous overlay."
            )
        a = a.astype("i4")
        if role == "roi":
            a = (a > 0).astype("i4")
    if not a.any():
        raise ValueError(f"{role} selection is empty. Check labels or threshold.")
    spacing = float(info.get("spacing", min(1.0, min(f.header.get_zooms()[:3]))))
    # Align to the atlas lattice when axis-aligned, including flipped axes.
    for j, (_, u, v) in enumerate(((1, 0, 2), (2, 0, 1), (0, 1, 2))):
        if j not in d["views"]:
            continue
        origin = f.affine[[u, v], 3]
        x, y = grid(d[f"box{j}"], spacing, 2 * spacing, origin)
        mat = plane_matrix(f.affine, d["xyz"], j)
        m = labels_at(a, mat, x, y)
        if role == "roi" and d.get("species") == "macaque":
            # Keep the filled target on this plane so the visible footprint can be
            # outlined continuously where the cortical atlas meets the pial surface.
            import shapely as sh
            from .contours import polygons

            geom = polygons(m.T, not d["exact"])
            if geom:
                origin2 = np.array([x[0], y[0]]) - spacing / 2
                rings = [
                    sh.LinearRing(np.asarray(r).reshape(-1, 2) * (spacing / 20) + origin2)
                    for r in geom["paths"][1]
                ]
                d["target_area", j] = sh.build_area(sh.MultiLineString(rings))
        # Keep labels outside this head from being shown. This does not register an atlas.
        seg, pairs = edges(m, x, y)
        if role == "atlas":
            keep = pairs[:, 0] > 0
            d[f"adjbrain{j}"] = combine(seg, pairs, keep, d["exact"])
            d[f"outerbrain{j}"] = combine(seg, pairs, ~keep, d["exact"])
        else:
            d[role + str(j)] = combine(seg, pairs, np.ones(len(seg), bool), d["exact"])
    if role == "atlas":
        found = any(len(d[key + str(j)]) for j in d["views"] for key in ["adjbrain", "outerbrain"])
    else:
        found = any(len(d[role + str(j)]) for j in d["views"])
    if not found:
        raise ValueError(
            f"No {role} contour intersects any view. Check image space, selected labels and XYZ."
        )
    d[role + "_name"] = info.get(
        "name", {"atlas": "Atlas boundaries", "custom": "Custom mask", "roi": "ROI"}[role]
    )
    d[role + "_from_file"] = True
    if role == "atlas":
        d["boundaries"].update(atlas=d["atlas_name"], shared="Between parcels")
    if role == "custom":
        d["boundaries"]["custom"] = d["custom_name"]


def verify_overlap(d, role):
    # Clip overlay segments to the support of this field, not to the positive field values.
    import shapely as sh

    found = 0
    keys = ["adjbrain", "outerbrain"] if role == "atlas" else [role]
    for j in d["views"]:
        if not any(len(d[k + str(j)]) for k in keys):
            continue
        if d["type"] in ("mesh", "demo"):
            clip_key = ("clip", j)
            if clip_key not in d:
                verts = np.concatenate(
                    [d[f"p{j}t{t}_xy"][d[f"p{j}t{t}_tri"]] for t in (1, 2) if f"p{j}t{t}_xy" in d]
                )
                d[clip_key] = sh.union_all(sh.polygons(verts), grid_size=1e-6)
            clip = d[clip_key]
        else:
            # Union of native tissue pixels as horizontal runs on this plane.
            x, y = d[f"gridX{j}"], d[f"gridY{j}"]
            m = d[f"mask{j}"].T > 0
            starts = np.diff(np.pad(m.astype("i1"), ((0, 0), (1, 1))), axis=1)
            r, c = np.where(starts == 1)
            end = np.where(starts == -1)[1]
            dx, dy = x[1] - x[0], y[1] - y[0]
            clip = sh.union_all(
                sh.box(
                    x[0] + dx * (c - 0.5), y[r] - dy / 2, x[0] + dx * (end - 0.5), y[r] + dy / 2
                ),
                grid_size=1e-6,
            )
        for key in keys:
            p = d[key + str(j)]
            if not len(p):
                continue
            if role == "roi" and ("target_area", j) in d:
                overlap = sh.intersection(d.pop(("target_area", j)), clip, grid_size=1e-6)
                outlines = [
                    np.asarray(ring.coords)
                    for part in sh.get_parts(overlap)
                    if part.geom_type == "Polygon" and not part.is_empty
                    for ring in (part.exterior, *part.interiors)
                ]
                d[key + str(j)] = pack(outlines)
                found += len(outlines)
                continue
            paths = [q[:-1] for q in np.split(p, np.where(np.isnan(p[:, 0]))[0] + 1) if len(q) > 2]
            cropped = sh.line_merge(
                sh.intersection(sh.MultiLineString(paths), clip, grid_size=1e-6)
            )
            arr = pack(
                [
                    np.asarray(part.coords)
                    for part in sh.get_parts(cropped)
                    if part.geom_type == "LineString"
                ]
            )
            d[key + str(j)] = arr
            found += len(arr)
    if not found:
        raise ValueError(f"No {role} contours inside plotted tissues. Check spatial registration.")
