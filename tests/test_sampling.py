"""Small generated fixtures cover non-contiguous labels and tissue interfaces."""

from itertools import permutations, product

import nibabel as nib
import numpy as np
import pytest

from brainsliceplot.scripts.fs.geometry import sample
from brainsliceplot.scripts.fs.project import demo, normalize, prepare


def load(config, directory):
    return prepare(normalize(config), directory)[0]


@pytest.fixture
def volume(tmp_path):
    x, _, z = np.indices((11, 12, 13))
    data = {
        "tissue": np.where(x < 5, 1, 2).astype("u1"),
        "field": np.where(x < 5, 0.0, 2.0).astype("f4"),
        "atlas": np.where(x < 5, 7, 803).astype("i4"),
        "brain": np.ones_like(x, "u1"),
        "custom": (z < 6).astype("u1"),
    }
    affine = np.eye(4)
    affine[:3, -1] = [-5, -6, -6]
    for name, a in data.items():
        nib.save(nib.Nifti1Image(a, affine), tmp_path / (name + ".nii.gz"))
    return dict(rows=[dict(label="Signal", path="field.nii.gz")], xyz=[-1, 0, 0], kind="volume")


def test_mask_only(volume, tmp_path):
    d = load({**volume, "mask": "brain.nii.gz"}, tmp_path)
    assert d["boundary"] == "none"


def test_custom_edge_and_independent_target(volume, tmp_path):
    volume.update(
        tissue="tissue.nii.gz",
        target={"path": "atlas.nii.gz", "labels": [7]},
        custom={"path": "custom.nii.gz"},
        boundary="custom",
    )
    d = load(volume, tmp_path)
    assert len(d["visible"]) == 3


def test_scope_and_missing_label(volume, tmp_path):
    volume.update(atlas="atlas.nii.gz", tissue="tissue.nii.gz", kind="roi", scope="gm")
    assert load(volume, tmp_path)["values"][0] == {7: None, 803: 2.0}


def test_grid_mismatch(volume, tmp_path):
    volume.update(atlas="atlas.nii.gz", kind="roi")
    image = nib.load(tmp_path / "field.nii.gz")
    affine = image.affine.copy()
    affine[0, 3] += 1
    nib.save(nib.Nifti1Image(image.get_fdata(), affine), tmp_path / "shift.nii.gz")
    volume["rows"][0]["path"] = "shift.nii.gz"
    with pytest.raises(ValueError, match="Grid mismatch"):
        load(volume, tmp_path)


def test_zero_range_and_duplicate_id(volume, tmp_path):
    content = "roi_id,score\n803,0\n7,0\n"
    table = tmp_path / "中文.csv"
    table.write_text(content, encoding="utf-8")
    c = dict(kind="roi", atlas="atlas.nii.gz", table=table.name, target={"labels": [803]})
    d = load(c, tmp_path)
    assert d["range"] == [0.0, 1.0] and d["values"][0] == {7: 0.0, 803: 0.0}
    table.write_text(content + "7,3\n", encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate"):
        load(c, tmp_path)


def test_negative_field_is_not_clipped(volume, tmp_path):
    field = nib.load(tmp_path / "field.nii.gz")
    data = field.get_fdata()
    data[4, 6, 6] = -0.25
    nib.save(nib.Nifti1Image(data, field.affine), tmp_path / "negative.nii.gz")
    volume["rows"][0]["path"] = "negative.nii.gz"
    with pytest.raises(ValueError, match="nonnegative"):
        load({**volume, "mask": "brain.nii.gz", "vmax": 1.0}, tmp_path)


def test_no_interpolation_through_tissue_interface(volume, tmp_path):
    d = load({**volume, "tissue": "tissue.nii.gz"}, tmp_path)
    x = np.array([-1.0, -0.7, -0.3, 0.0])
    field, tags = sample(d, 0, x, np.array([0.0, 0.25]))
    assert np.array_equal(tags[0], [1, 1, 2, 2])
    assert np.allclose(field[0, :, 0], [0.0, 0.0, 2.0, 2.0])


@pytest.mark.parametrize(
    "config",
    [
        dict(
            kind="volume",
            style="fem",
            mask="a.nii.gz",
            xyz=[0, 0, 0],
            rows=[dict(label="foo", path="v.nii.gz")],
        ),
        dict(kind="roi", atlas="@bn246", table="@means", style="smooth"),
        dict(kind="demo", line={"alpha": 1.2}),
        dict(kind="demo", xyz=[-1, 2, 3]),
        dict(kind="demo", unit="t"),
    ],
)
def test_invalid_style_or_geometry(config):
    with pytest.raises(ValueError):
        normalize(config)


def test_demo_gm(tmp_path):
    d = load(demo("roi-gm"), tmp_path)
    assert d["coverage"] == [245, 245] and d["values"][1][233] is None
    assert np.isclose(d["values"][0][49], 0.229712852)


@pytest.mark.parametrize("extension", ["npz", "msh", "vtu", "vtk"])
def test_mesh_cell_scalars_and_vectors(extension, tmp_path):
    pytest.importorskip("pyvista")
    meshio = pytest.importorskip("meshio")
    # Six tetrahedra in each octant of a two-tissue cube.
    p = np.asarray(list(product([-4.0, 0.0, 4.0], repeat=3)))
    cells = []
    for corner in product(range(2), repeat=3):
        for perm in permutations(range(3)):
            q = np.array(corner)
            ids = [np.ravel_multi_index(q, (3, 3, 3))]
            for ax in perm:
                q[ax] += 1
                ids.append(np.ravel_multi_index(q, (3, 3, 3)))
            cells.append(ids)
    t = np.array(cells, "i4")
    tags = 1 + (p[t, 0].mean(1) > 0).astype("i4")
    scalar = np.where(tags == 1, 0.1, 0.8)
    vector = np.column_stack([scalar * 0.6, scalar * 0.8, scalar * 0])
    path = tmp_path / ("fixture." + extension)
    if extension == "npz":
        np.savez(path, points=p, tet=t, tags=tags, magnE=scalar, E=vector)
    else:
        cd = {"magnE": [scalar], "E": [vector]}
        if extension == "msh":
            cd.update({"gmsh:physical": [tags], "gmsh:geometrical": [tags]})
        else:
            cd["tags"] = [tags]
        meshio.write(
            str(path),
            meshio.Mesh(p, [("tetra", t)], cell_data=cd),
            file_format="gmsh22" if extension == "msh" else extension,
            binary=True,
        )
    cfg = dict(
        kind="mesh",
        mesh=path.name,
        xyz=[1.0, 0.25, -0.75],
        vmax=1.0,
        rows=[dict(label="Scalar", field="magnE"), dict(label="Magnitude", field="E")],
    )
    for style in ("fem", "smooth", "voxel"):
        d = load({**cfg, "style": style}, tmp_path)
        x = np.array([-3.0, -1.0, 1.0, 3.0])
        f, m = sample(d, 0, x, x)
        assert np.allclose(f[:, :2], 0.1, atol=2.0e-6) and np.allclose(f[:, 2:], 0.8, atol=2.0e-6)
        assert np.array_equal(m[0], [1, 1, 2, 2])
