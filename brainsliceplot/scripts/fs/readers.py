"""Project import. Never infer an atlas transform, solver field or anatomical side from file names."""

from pathlib import Path
import numpy as np
from .geometry import PLANES, grid, sample, tissue_edges
from .colors import ROOT
from .lines import read_img, edges, combine


def demo(d):
    for file in ["cut0", "cut1", "cut2", "boundaries", "example_lines"]:
        with np.load(ROOT / "demo" / (file + ".npz"), allow_pickle=False) as f:
            d.update(dict(f))
    alt = d["montage"] == "example"
    d.update(
        type="demo",
        channels=[2, 3] if alt else [0, 1],
        rows=["TI  ·  4 electrodes", "tACS  ·  4 electrodes"],
        unit="V/m",
        voxel_mm=1.0,
        boundaries={
            "tissue": "Gray–white matter boundary",
            "atlas": "Brainnetome boundaries",
            "shared": "Between parcels",
            "custom": "Frontal TI ≥ 0.25 V/m",
        },
    )
    if d["exact"]:
        for j in range(3):
            for k in ("adjbrain", "outerbrain", "custom"):
                d[k + str(j)] = d["exact" + k + str(j)]


def pick_field(a, key):
    if key not in a:
        raise ValueError(f"Field {key!r} missing. Available fields: {list(a.keys())}")
    x = np.asarray(a[key])
    if np.iscomplexobj(x):
        raise ValueError("Supply real field data.")
    if x.ndim == 2 and x.shape[1] == 3:
        x = np.linalg.norm(x.astype("f8"), axis=1)
    elif x.ndim == 2 and x.shape[1] == 1:
        x = x[:, 0]
    if x.ndim != 1:
        raise ValueError("Supply scalar cell data or a three-component cell vector.")
    return x


def load_mesh(path, rows, tag_name):
    path = Path(path)
    ext = path.suffix.lower()
    if ext == ".npz":
        with np.load(path, allow_pickle=False) as z:
            p = z["points"]
            tri = z["tet"]
            tags = pick_field(z, tag_name or "tags")
            fields = np.column_stack([pick_field(z, r["field"]) for r in rows])
    elif ext in (".msh", ".vtk"):
        import meshio

        mesh = meshio.read(
            str(path), file_format="gmsh" if path.suffix.lower() == ".msh" else "vtk"
        )
        p = mesh.points
        tri = mesh.get_cells_type("tetra")
        data = {key: vals["tetra"] for key, vals in mesh.cell_data_dict.items() if "tetra" in vals}
        tags = pick_field(data, tag_name or ("gmsh:physical" if ext == ".msh" else "tags"))
        fields = np.column_stack([pick_field(data, r["field"]) for r in rows])
    elif ext == ".vtu":
        import pyvista as pv

        mesh = pv.read(str(path))
        if not isinstance(mesh, pv.UnstructuredGrid):
            raise ValueError("Supply an unstructured grid of tetrahedra.")
        mesh = mesh.extract_cells(mesh.celltypes == pv.CellType.TETRA)
        p = mesh.points
        tri = mesh.cells.reshape(-1, 5)[:, 1:]
        data = mesh.cell_data
        tags = pick_field(data, tag_name or "tags")
        fields = np.column_stack([pick_field(data, r["field"]) for r in rows])
    else:
        raise ValueError("Mesh formats supported: SimNIBS .msh, .npz, .vtu and .vtk.")
    if len(tri) == 0 or tri.ndim != 2 or tri.shape[1] != 4 or tri.min() < 0 or tri.max() >= len(p):
        raise ValueError(
            "Invalid or empty tetrahedral connectivity. NPZ needs zero-based tet[n,4]."
        )
    if len(tri) != len(tags) or len(tri) != len(fields) or not np.issubdtype(tri.dtype, np.integer):
        raise ValueError("Each tetrahedron needs one tissue tag and one value per field.")
    if not np.isfinite(p).all() or not np.isfinite(tags).all() or not np.all(tags == np.rint(tags)):
        raise ValueError("Invalid coordinates or non-integer tissue IDs.")
    return np.asarray(p, "f8"), tri, tags, fields


def check_values(x):
    if not np.isfinite(x).all():
        raise ValueError("Non-finite values inside selected tissue.")


def mesh_fields(cfg):
    """Rows may refer to different files if all retained tetrahedra and points coincide."""
    rows = cfg["rows"]
    paths = [r.get("mesh", cfg["mesh"]) for r in rows]
    if len(set(paths)) == 1:
        return load_mesh(paths[0], rows, cfg.get("tag_field"))
    base = None
    for path in dict.fromkeys(paths):
        ix = [i for i, p in enumerate(paths) if p == path]
        p, t, tag, v = load_mesh(path, [rows[i] for i in ix], cfg.get("tag_field"))
        keep = np.isin(tag, cfg.get("tags", [1, 2]))
        if not keep.any():
            raise ValueError(f"No selected tissues in {path}.")
        ids, inverse = np.unique(t[keep], return_inverse=True)
        geo = (p[ids], inverse.reshape(-1, 4), tag[keep])
        if base is None:
            base = geo
            vals = np.zeros((len(geo[1]), len(rows)), dtype="f8")
        elif (
            geo[0].shape != base[0].shape
            or not np.array_equal(geo[1], base[1])
            or not np.array_equal(geo[2], base[2])
            or not np.allclose(geo[0], base[0], atol=1e-6, rtol=0)
        ):
            raise ValueError(
                "Brain meshes do not match. Use separate projects or aligned NIfTI fields."
            )
        vals[:, ix] = v[keep]
        del p, t, tag, v, geo, ids, inverse
    return (*base, vals)


def prepare_mesh(d, cfg):
    try:
        import pyvista as pv
    except ImportError as exc:
        raise ImportError(
            'Install "brainsliceplot[mesh]" from the project (pip install ".[mesh]") '
            "or scripts/requirements-full.txt for tetrahedral meshes. "
            "The macaque-volume and macaque-roi demos only need the base dependencies."
        ) from exc

    rows = cfg["rows"]
    p, t, tag, vals = mesh_fields(cfg)
    d["limits"] = []
    d["type"] = "mesh"
    d["channels"] = list(range(len(rows)))
    for role, tagval in enumerate(d["tags"], 1):
        sel = tag == tagval
        if not sel.any():
            raise ValueError(f"Tissue tag {tagval} missing. Available tags: {np.unique(tag)}")
        ids, inv = np.unique(t[sel], return_inverse=True)
        xyz = p[ids]
        tet = inv.reshape(-1, 4)
        f = vals[sel].astype("f8")
        check_values(f)
        d["limits"].extend([float(f.min()), float(f.max())])
        vol = np.abs(np.linalg.det(xyz[tet[:, 1:]] - xyz[tet[:, 0], None, :])) / 6
        if np.any(vol <= 0):
            raise ValueError("Zero volume tetrahedra detected.")
        idx = tet.ravel()
        mass = np.bincount(idx, weights=vol.repeat(4))
        nod = np.column_stack([np.bincount(idx, weights=(vol * v).repeat(4)) / mass for v in f.T])
        grid3 = pv.UnstructuredGrid({pv.CellType.TETRA: tet}, xyz)
        grid3.point_data["value"] = nod
        grid3.cell_data["element"] = f
        for j, (k, a, b) in enumerate(PLANES):
            if j not in d["views"]:
                continue
            sec = grid3.slice(normal=np.eye(3)[k], origin=d["xyz"], generate_triangles=True)
            if not sec.n_cells:
                continue
            if not sec.is_all_triangles:
                raise ValueError("Invalid PyVista section.")
            key = f"p{j}t{role}_"
            d[key + "xy"] = np.asarray(sec.points[:, [a, b]], "f8")
            d[key + "tri"] = np.asarray(sec.faces.reshape(-1, 4)[:, 1:], "i4")
            d[key + "cell"] = np.array(sec.cell_data["element"], "f4").reshape(-1, len(rows))
            d[key + "nodal"] = np.array(sec.point_data["value"], "f4").reshape(-1, len(rows))
        del grid3, vol, nod, xyz, tet, idx
    for j in d["views"]:
        box, lines = tissue_edges(d, j)
        d[f"box{j}"] = box
        d[f"gmwm{j}"] = lines
        x, y = grid(box, d["voxel_mm"])
        f, tissue = sample(d, j, x, y)
        if d["style"] == "voxel" and not np.any(tissue):
            raise ValueError("Empty voxel section. Check selected coordinates or spacing.")
        save_grid(d, j, x, y, f, tissue)


def save_grid(d, j, x, y, f, tissue):
    d[f"gridX{j}"] = x
    d[f"gridY{j}"] = y
    d[f"vox{j}"] = f.transpose(1, 0, 2)
    d[f"mask{j}"] = tissue.T


def prepare_volume(d, cfg):
    import nibabel as nib
    from nibabel.processing import resample_from_to

    imgs = [read_img(row["path"]) for row in cfg["rows"]]
    base = imgs[0]
    shape = base.shape
    affine = base.affine

    def aligned(im):
        return im.shape == shape and np.allclose(im.affine, affine, rtol=0, atol=1.0e-5)

    if not all(aligned(im) for im in imgs):
        raise ValueError(
            "All field images must use the same voxel grid. Register and resample them first."
        )
    data = np.stack([im.get_fdata(dtype=np.float32, caching="unchanged") for im in imgs], -1)
    if "tissue" in cfg or "mask" in cfg:
        s = read_img(cfg.get("tissue", cfg.get("mask")))
        if not aligned(s):
            s = resample_from_to(s, (shape, affine), order=0)
        a = np.asarray(s.dataobj)
        if not np.isfinite(a).all():
            raise ValueError("Tissue or mask contains non-finite values.")
        if "tissue" in cfg:
            if not np.all(a == np.rint(a)):
                raise ValueError("Tissue codes must be integers.")
            mask = np.zeros(shape, "u1")
            for code, tag in enumerate(d["tags"], 1):
                mask[a == tag] = code
                if not np.any(mask == code):
                    raise ValueError(f"Tissue tag {tag} absent from target grid.")
        else:
            mask = (a > 0).astype("u1")
    else:
        raise ValueError(
            "Provide a tissue segmentation or a brain mask. Zero is a valid field value."
        )
    if not np.any(mask):
        raise ValueError("Empty brain mask.")
    vv = data[mask > 0]
    check_values(vv)
    d["limits"] = [float(vv.min()), float(vv.max())]
    del vv
    d.update(
        type="volume", volume=data, tissue=mask, affine=affine, channels=list(range(len(imgs)))
    )
    corners = np.array(np.meshgrid(*[(-0.5, n - 0.5) for n in shape])).reshape(3, -1).T
    w = nib.affines.apply_affine(affine, corners)
    for j, (k, a, b) in enumerate(PLANES):
        if j not in d["views"]:
            continue
        box = np.array([w.min(0)[[a, b]], w.max(0)[[a, b]]])
        x, y = grid(box, d["voxel_mm"], origin=affine[[a, b], 3])
        f, t = sample(d, j, x, y, linear=False)
        iy, ix = np.where(t > 0)
        if not len(iy):
            raise ValueError(f"Empty view {j}. Check slice coordinates, mask and affine.")
        half = d["voxel_mm"] / 2
        d[f"box{j}"] = np.array(
            [[x[ix.min()] - half, y[iy.min()] - half], [x[ix.max()] + half, y[iy.max()] + half]]
        )
        save_grid(d, j, x, y, f, t)
        if d["boundary"] == "tissue":
            seg, pairs = edges(t.T, x, y)
            d[f"gmwm{j}"] = combine(seg, pairs, pairs[:, 0] > 0, d["exact"])
