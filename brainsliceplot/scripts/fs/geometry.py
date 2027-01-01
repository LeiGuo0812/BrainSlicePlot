"""World-space orthogonal sections, in mm. Each plane has local (horizontal, vertical) axes."""

import numpy as np
from numba import njit

PLANES = ((1, 0, 2), (2, 0, 1), (0, 1, 2))
NAMES = ("Coronal", "Axial", "Sagittal")
DIRECTIONS = (("R", "L"), ("L", "R"), ("P", "A"))


def pack(paths):
    a = [np.vstack([p, [np.nan, np.nan]]) for p in paths if len(p) > 1]
    return np.vstack(a) if a else np.empty((0, 2))


def grid(box, spacing, pad=1.0, origin=(0.0, 0.0)):
    spacing = np.broadcast_to(spacing, (2,)).astype(float)
    if not np.isfinite(spacing).all() or np.min(spacing) <= 0:
        raise ValueError("Grid spacing must be positive.")
    lo, hi = np.asarray(box)
    start = np.floor((lo - np.asarray(origin) - pad) / spacing)
    end = np.ceil((hi - np.asarray(origin) + pad) / spacing)
    if np.prod(end - start + 1) > 24_000_000:
        raise ValueError("Slice is too large. Check coordinates, units (mm) or spacing.")
    return [origin[k] + np.arange(start[k], end[k] + 1) * spacing[k] for k in (0, 1)]


def ext(x, y):
    a = (x[1] - x[0]) / 2
    b = (y[1] - y[0]) / 2
    return [x[0] - a, x[-1] + a, y[0] - b, y[-1] + b]


@njit(cache=False)
def shade(p, tri, values, field, tags, tissue):
    # Barycentric interpolation inside actual tetrahedron/plane intersections.
    for el in range(len(tri)):
        i, j, k = tri[el]
        a, b = p[i]
        c, d = p[j]
        e, g = p[k]
        det = (c - a) * (g - b) - (e - a) * (d - b)
        if abs(det) < 1e-16:
            continue
        eps = 1.0e-8
        x0 = max(0, int(np.ceil(min(a, c, e) - eps)))
        x1 = min(tags.shape[1] - 1, int(np.floor(max(a, c, e) + eps)))
        y0 = max(0, int(np.ceil(min(b, d, g) - eps)))
        y1 = min(tags.shape[0] - 1, int(np.floor(max(b, d, g) + eps)))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                v = ((x - a) * (g - b) - (y - b) * (e - a)) / det
                if v < -eps or v > 1 + eps:
                    continue
                u = ((c - a) * (y - b) - (d - b) * (x - a)) / det
                w = 1.0 - u - v
                if min(w, u) < -eps:
                    continue
                tags[y, x] = tissue
                for r in range(field.shape[2]):
                    field[y, x, r] = w * values[i, r] + v * values[j, r] + u * values[k, r]


def mesh_sample(d, j, x, y):
    f = np.zeros((len(y), len(x), 4 if d["type"] == "demo" else len(d["rows"])), "f4")
    m = np.zeros(f.shape[:2], "u1")
    for t in [1, 2]:
        key = f"p{j}t{t}_"
        if key + "xy" not in d:
            continue
        pix = (d[key + "xy"] - [x[0], y[0]]) / [x[1] - x[0], y[1] - y[0]]
        shade(pix, d[key + "tri"], d[key + "nodal"], f, m, t)
    return f, m


@njit(cache=False)
def sample_volume(data, mask, mat, x, y, linear):
    # mat maps (u,v,1) on the selected RAS plane to image indices.
    # Reject any corner belonging to a different tissue from the nearest centre.
    out = np.zeros((len(y), len(x), data.shape[-1]), np.float32)
    tag = np.zeros((len(y), len(x)), np.uint8)
    nx, ny, nz = mask.shape
    for iy in range(len(y)):
        for ix in range(len(x)):
            a = mat[0, 0] * x[ix] + mat[0, 1] * y[iy] + mat[0, 2]
            b = mat[1, 0] * x[ix] + mat[1, 1] * y[iy] + mat[1, 2]
            c = mat[2, 0] * x[ix] + mat[2, 1] * y[iy] + mat[2, 2]
            i = int(np.floor(a + 0.5))
            j = int(np.floor(b + 0.5))
            k = int(np.floor(c + 0.5))
            if i < 0 or j < 0 or k < 0 or i >= nx or j >= ny or k >= nz:
                continue
            t = mask[i, j, k]
            if t == 0:
                continue
            tag[iy, ix] = t
            if not linear:
                out[iy, ix, :] = data[i, j, k, :]
                continue
            u = int(np.floor(a))
            v = int(np.floor(b))
            w = int(np.floor(c))
            total = 0.0
            for l in range(u, u + 2):
                if l < 0 or l >= nx:
                    continue
                for m in range(v, v + 2):
                    if m < 0 or m >= ny:
                        continue
                    for n in range(w, w + 2):
                        if n < 0 or n >= nz or mask[l, m, n] != t:
                            continue
                        weight = (1.0 - abs(a - l)) * (1.0 - abs(b - m)) * (1.0 - abs(c - n))
                        total += weight
                        for h in range(data.shape[-1]):
                            out[iy, ix, h] += weight * data[l, m, n, h]
            if total > 0:
                for h in range(data.shape[-1]):
                    out[iy, ix, h] /= total
    return out, tag


def plane_matrix(affine, xyz, j):
    k, a, b = PLANES[j]
    s = np.zeros((4, 3))
    s[a, 0] = s[b, 1] = s[3, 2] = 1.0
    s[k, 2] = xyz[k]
    return np.ascontiguousarray((np.linalg.inv(affine) @ s)[:3])


def sample(d, j, x, y, linear=True):
    if d["type"] == "volume":
        return sample_volume(
            d["volume"], d["tissue"], plane_matrix(d["affine"], d["xyz"], j), x, y, linear
        )
    return mesh_sample(d, j, x, y)


def image(d, j, style, s):
    # The cached example keeps the original 1-mm voxel cuts, including X decreasing to the left.
    if style == "voxel":
        x, y = d[f"gridX{j}"], d[f"gridY{j}"]
        f, t = d[f"vox{j}"].transpose(1, 0, 2), d[f"mask{j}"].T
        if x[1] < x[0]:
            x = x[::-1]
            f = f[:, ::-1]
            t = t[:, ::-1]
        if y[1] < y[0]:
            y = y[::-1]
            f = f[::-1]
            t = t[::-1]
    else:
        key = ("dense", j, s)
        if key not in d:
            x, y = grid(d[f"box{j}"], 1.0 / s)
            f, t = sample(d, j, x, y)
            d[key] = (f, t, x, y)
        f, t, x, y = d[key]
    return f, t, ext(x, y)


def tissue_edges(d, j):
    pieces = [f"p{j}t{t}_" for t in [1, 2] if f"p{j}t{t}_xy" in d]
    xy = []
    tr = []
    material = []
    offset = 0
    for n, key in enumerate(pieces):
        xy.append(d[key + "xy"])
        tr.append(d[key + "tri"] + offset)
        material.extend([n] * len(tr[-1]))
        offset += len(xy[-1])
    if not tr:
        raise ValueError("Selected plane does not intersect the retained tissues.")
    xy = np.vstack(xy)
    tri = np.vstack(tr)
    ids = np.unique(np.round(xy, 5), axis=0, return_inverse=True)[1].reshape(-1)
    edges = tri[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2)
    codes = np.sort(ids[edges], axis=1).astype(np.int64)
    key = codes[:, 0] * np.int64(len(xy)) + codes[:, 1]
    order = np.argsort(key)
    a, b = order[:-1], order[1:]
    mat = np.repeat(material, 3)
    keep = (key[a] == key[b]) & (mat[a] != mat[b])
    return np.stack([xy.min(0), xy.max(0)]), xy[edges[a[keep]]]
