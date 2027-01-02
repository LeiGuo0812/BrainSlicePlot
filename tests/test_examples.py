"""Use the checkout examples and the installed renderer, without network access."""

import csv
import shutil
from pathlib import Path

import numpy as np
import pytest

from brainsliceplot.scripts.brainsliceplot import parser, read, run
from brainsliceplot.scripts.fs.project import normalize, prepare

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def evaluate(name):
    cfg = normalize(read(EXAMPLES / f"{name}.json"))
    return prepare(cfg, EXAMPLES)[0]


def cli(*args):
    return run(parser().parse_args([str(a) for a in args]))


def test_full_volume_reproduces_246_means():
    direct = evaluate("means")
    reference = evaluate("roi")
    assert direct["coverage"] == reference["coverage"] == [246, 246]
    for actual, expected in zip(direct["values"], reference["values"], strict=True):
        ids = list(range(1, 247))
        np.testing.assert_allclose(
            [actual[i] for i in ids], [expected[i] for i in ids], rtol=0, atol=5.01e-10
        )


def test_macaque_table_reproduces_both_268_region_maps():
    direct = evaluate("macaque-roi")
    table = evaluate("macaque-table")
    assert table["coverage"] == direct["coverage"] == [268, 268]
    assert table["table"] == direct["table"]


def test_montage_includes_every_label():
    d = evaluate("axial")
    assert set(d["seen_ids"]) == set(range(1, 247))


@pytest.mark.parametrize("example", ["voxel", "fem", "smooth", "volume"])
def test_preview_render(tmp_path, example):
    dest = tmp_path / example
    cli("--project", EXAMPLES / (example + ".json"), "--out", dest, "--dpi", 65, "--formats", "png")
    assert dest.with_suffix(".png").read_bytes().startswith(b"\x89PNG")
    assert read(dest.with_suffix(".record.json"))["display"] == [0.0, 0.45]


def test_relocate_verify_and_handle_missing_values(tmp_path):
    src = tmp_path / "数据"
    src.mkdir()
    for f in ("results.tsv", "signed.json"):
        shutil.copyfile(Path(__file__).parent / "fixtures" / f, src / f)
    stem = src / "out" / "map"
    cli(
        "--project",
        src / "signed.json",
        "--out",
        stem,
        "--dpi",
        68,
        "--formats",
        "png",
        "pdf",
        "svg",
        "html",
    )
    for ext in ("png", "pdf", "svg", "html"):
        assert stem.with_suffix("." + ext).stat().st_size > 1024
    with stem.with_suffix(".roi.csv").open(encoding="utf-8-sig", newline="") as fp:
        rows = {int(r["roi_id"]): r["t_value"] for r in csv.DictReader(fp)}
    assert rows[52] == "" and float(rows[51]) == 0.0 and float(rows[50]) == -2.3
    record = read(stem.with_suffix(".record.json"))
    assert record["display"] == [-4.0, 4.0] and record["valid_parcels"] == [3]
    moved = tmp_path / "relocated"
    src.rename(moved)
    out = moved / "out"
    replay = [
        "--project",
        out / "map.resolved.json",
        "--verify",
        out / "map.record.json",
        "--formats",
        "png",
    ]
    cli(*replay, "--out", moved / "check")
    assert (moved / "check.png").read_bytes() == (out / "map.png").read_bytes()
    with pytest.raises(FileExistsError):
        cli(*replay, "--out", moved / "check")
    path = moved / "results.tsv"
    path.write_text(path.read_text(encoding="utf-8").replace("2.3", "2.2"), encoding="utf-8")
    with pytest.raises(ValueError, match="fingerprints changed"):
        cli(*replay, "--out", moved / "different")
    assert not (moved / "different.png").exists()
