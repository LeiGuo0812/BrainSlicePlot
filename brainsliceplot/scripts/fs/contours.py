"""Per-parcel vector boundaries, fixed intersections and bounded corner rounding."""

import numpy as np


def polygons(a, smooth=True):
    h, w = a.shape
    bounds = np.where(a != 0)
    if not bounds[0].size:
        return None
    p = np.pad(a.astype("int64"), 1)
    pitch = w + 1
    # one directed edge per incident parcel; opposite traversal for a neighbor
    starts = []
    ends = []
    labels = []
    for left, right, vertical in [
        (p[1:-1, :-1], p[1:-1, 1:], True),
        (p[:-1, 1:-1], p[1:, 1:-1], False),
    ]:
        r, c = np.where(left != right)
        first = r * pitch + c
        second = first + (pitch if vertical else 1)
        if not vertical:
            first, second = second, first
        starts.append(first)
        ends.append(second)
        labels.extend([(first, second, left[r, c]), (second, first, right[r, c])])
    u = np.concatenate(starts)
    v = np.concatenate(ends)
    edges = {}
    for b, e, labs in labels:
        for f, g, k in zip(b.tolist(), e.tolist(), labs.tolist()):
            if not k:
                continue
            pool = edges.setdefault(k, {})
            pool.setdefault(f, []).append(g)
    n = (h + 1) * pitch
    knots = np.unique(np.r_[u, v])
    pt = np.zeros((n, 2), "f8")
    pt[knots, 0] = knots % pitch
    pt[knots, 1] = knots // pitch
    if smooth:
        degree = np.bincount(np.r_[u, v], minlength=n)
        ii = np.where(degree == 2)[0]
        orig = pt.copy()
        for _ in range(3):
            for dim in (0, 1):
                sums = np.bincount(np.r_[u, v], weights=np.r_[pt[v, dim], pt[u, dim]], minlength=n)
                pt[ii, dim] = 0.5 * pt[ii, dim] + 0.25 * sums[ii]
        shift = pt[ii] - orig[ii]
        lim = np.maximum(1.0, np.linalg.norm(shift, axis=1) / 0.48)
        pt[ii] = orig[ii] + shift / lim[:, None]
    # Fixed point in twentieths of a mm; fill with nonzero winding including holes.
    pt = np.rint(20 * pt).astype("i4")
    flat = {}
    for k, pool in edges.items():
        rings = []
        while pool:
            start = cur = next(iter(pool))
            chain = []
            while True:
                chain.append(cur)
                nxt = pool[cur].pop()
                if not pool[cur]:
                    del pool[cur]
                cur = nxt
                if cur == start:
                    break
            q = pt[chain]
            # Drop vertices on long straight stretches, retaining the shared curve.
            before = q - np.roll(q, 1, axis=0)
            after = np.roll(q, -1, axis=0) - q
            sel = (before[:, 0] * after[:, 1] - before[:, 1] * after[:, 0]) != 0
            q = q[sel]
            if len(q) >= 3:
                rings.append(q.reshape(-1).tolist())
        if rings:
            flat[k] = rings
    return {
        "box": [
            int(bounds[1].min()),
            int(bounds[0].min()),
            int(bounds[1].max() + 1),
            int(bounds[0].max() + 1),
        ],
        "paths": flat,
    }
