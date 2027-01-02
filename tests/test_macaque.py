"""Species separation, bilateral labels, geometry and replay on the shipped macaque data."""

import csv
from pathlib import Path

import nibabel as nib
import numpy as np
import pytest

from brainsliceplot.scripts.brainsliceplot import parser, read, run
from brainsliceplot.scripts.fs.colors import ROOT
from brainsliceplot.scripts.fs.macaque import LABELS
from brainsliceplot.scripts.fs.project import ASSETS, demo, normalize, prepare


def load(name):
    return nib.load(ROOT / ASSETS[name])


def test_anatomy_and_lateralization():
    original, split, tissue = map(load, ("@charm6", "@charm6-lr", "@nmt-tissue"))
    assert original.shape == split.shape == tissue.shape == (128, 156, 100)
    assert np.array_equal(original.affine, split.affine)
    assert np.array_equal(original.affine, tissue.affine)
    assert nib.aff2axcodes(original.affine) == ("R", "A", "S")
    atlas, both = np.asarray(split.dataobj), np.asarray(original.dataobj)
    assert np.array_equal(atlas % 1000, both)
    assert len(np.unique(both)) == 135
    assert len(np.unique(atlas)) == 269
    assert set(np.unique(np.asarray(tissue.dataobj))) == {0, 1, 2}
    xyz = nib.affines.apply_affine(split.affine, np.argwhere(both > 0))
    np.testing.assert_array_equal(atlas[both > 0] // 1000, np.where(xyz[:, 0] < 0, 1, 2))
    with LABELS.open() as stream:
        names = {int(r["roi_id"]): r for r in csv.DictReader(stream, delimiter="\t")}
    assert set(names) == set(np.unique(atlas)) - {0}
    assert names[1032]["abbreviation"] == names[2032]["abbreviation"] == "area_13m"
    for sign, key in [(-1, 1032), (1, 2032)]:
        xyz = [sign * 8.25, 30.875, 17.125]
        ijk = nib.affines.apply_affine(np.linalg.inv(split.affine), xyz)
        assert atlas[tuple(ijk.astype(int))] == key


def test_defaults_and_species():
    for name in ("field", "roi", "example", "roi-gm"):
        assert normalize(demo(name))["species"] == "human"
        assert normalize(demo(name))["voxel_mm"] == 1
    assert demo("field", "macaque") == demo("macaque")
    assert demo("roi", "macaque") == demo("macaque-roi")
    for name in ("macaque", "macaque-roi", "macaque-volume", "macaque-roi-gm"):
        cfg = normalize(demo(name))
        assert cfg["voxel_mm"] == 0.5 and cfg["layout"]["bar_mm"] == 10
        assert cfg["layout"]["orientation"] == "reference"
        assert cfg["target"]["name"] == "Left 13m"
        assert cfg["target"]["color"] == "#04d6d6"
        base = normalize(
            demo("roi" if cfg["kind"] == "roi" else "field") | {"boundary": cfg["boundary"]}
        )
        assert cfg["line"] == base["line"]
        assert cfg["palette"] == base["palette"]


@pytest.mark.parametrize(
    "overrides",
    [
        {"species": "human"},
        {"atlas": "@bn246"},
        {"target": {"path": "@bn246", "labels": [49]}},
        {"custom": "@tissue"},
        {"unit": "mV/m"},
        {"tissue": "@nmt-tissue"},
        {"tags": [2, 1]},
        {"target": {"labels": [32]}},
    ],
)
def test_mismatch_guard(overrides):
    with pytest.raises(ValueError):
        normalize(demo("macaque-volume") | overrides)


def test_individual_data_never_gets_a_template():
    q = normalize(
        dict(
            kind="volume",
            species="macaque",
            mask="mask.nii.gz",
            xyz=[1, 2, 3],
            rows=[dict(path="field.nii.gz", label="Field")],
            voxel_mm=0.25,
        )
    )
    assert "atlas" not in q and "tissue" not in q
    assert q["voxel_mm"] == 0.25 and q["boundary"] == "none" and not q["target"]["show"]


def test_target_names():
    assert (
        normalize(demo("macaque-roi") | dict(atlas="@charm6", target={"labels": [32]}))["target"][
            "name"
        ]
        == "Bilateral 13m"
    )
    assert (
        normalize(demo("macaque-roi") | dict(target={"labels": [2032]}))["target"]["name"]
        == "Right 13m"
    )


@pytest.mark.parametrize("gm", [False, True])
def test_all_means_independently(gm, tmp_path):
    cfg = normalize(demo("macaque-roi-gm" if gm else "macaque-roi"))
    d, _ = prepare(cfg, tmp_path)
    assert d["coverage"] == [268, 268]
    atlas = np.asarray(load("@charm6-lr").dataobj)
    tissue = np.asarray(load("@macaque-tissue").dataobj)
    valid = ((tissue == 2) if gm else (tissue > 0)) & (atlas > 0)
    ids = np.unique(atlas[valid])
    for row, key in zip(d["values"], ["@macaque-ti", "@macaque-tacs"], strict=True):
        from scipy.ndimage import mean

        expected = mean(load(key).get_fdata(), labels=np.where(valid, atlas, 0), index=ids)
        np.testing.assert_allclose([row[k] for k in ids], expected, atol=1e-9, rtol=0)


def test_table_and_sparse_replay(tmp_path):
    table = tmp_path / "values.tsv"
    table.write_text("roi_id\tscore\n1032\t0.1\n2032\t0\n")
    cfg = normalize(
        dict(
            kind="roi",
            table=table.name,
            atlas="@charm6-lr",
            tissue="@nmt-tissue",
            target=dict(labels=[2032]),
        )
    )
    d, _ = prepare(cfg, tmp_path)
    assert d["xyz"][0] > 0 and d["visible"] == ["coronal", "axial", "sagittal"]
    assert d["range"] == [0.0, 0.1]
    assert d["values"][0][2032] == 0 and d["values"][0][1004] is None
    assert d["coverage"] == [2]
    cfg["atlas"] = "@charm6"
    cfg["target"]["labels"] = [32]
    with pytest.raises(ValueError, match="Unknown or duplicate"):
        prepare(cfg, tmp_path)


def test_macaque_mesh_is_not_a_fixed_cut(tmp_path):
    pytest.importorskip("pyvista")
    cfg = normalize(demo("macaque") | dict(xyz=[8.25, 30.875, 17.125], target=dict(labels=[2032])))
    d, _ = prepare(cfg, tmp_path)
    assert d["type"] == "mesh" and d["visible"] == ["coronal", "axial", "sagittal"]
    for j in range(3):
        assert len(d[f"gmwm{j}"]) > 0
        outline = d[f"roi{j}"]
        for ring in np.split(outline, np.where(np.isnan(outline[:, 0]))[0] + 1):
            if len(ring):
                np.testing.assert_allclose(ring[0], ring[-2])
                if j != 2:
                    assert np.all(ring[:-1, 0] > 0)


def test_right_target_cli_replay(tmp_path):
    cli = parser()
    out = tmp_path / "first"
    run(
        cli.parse_args(
            [
                "--demo",
                "macaque-volume",
                "--boundary",
                "custom",
                "--palette",
                "ink",
                "--target-id",
                "2032",
                "--xyz",
                "8.25",
                "30.875",
                "17.125",
                "--style",
                "smooth",
                "--bar-mm",
                "5",
                "--voxel-mm",
                "0.5",
                "--formats",
                "png",
                "--dpi",
                "65",
                "--out",
                str(out),
            ]
        )
    )
    cfg = out.with_suffix(".resolved.json")
    rec = out.with_suffix(".record.json")
    assert read(cfg)["target"]["name"] == "Right 13m"
    assert read(cfg)["layout"]["bar_mm"] == 5
    assert read(rec)["space"] == "NMT v2.0 symmetric"
    assert read(rec)["target_visible_in"] == ["coronal", "axial", "sagittal"]
    run(
        cli.parse_args(
            ["--project", str(cfg), "--verify", str(rec), "--out", str(tmp_path / "again")]
        )
    )
    assert out.with_suffix(".png").read_bytes() == (tmp_path / "again.png").read_bytes()


def test_no_human_data_in_macaque_projects():
    examples = Path(__file__).resolve().parents[1] / "examples"
    for path in examples.glob("macaque*.json"):
        cfg = normalize(read(path))
        assert cfg["species"] == "macaque" and cfg["atlas"] == "@charm6-lr"
