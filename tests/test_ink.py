"""Invariants for the sequential ink palette and its CLI/HTML entry points."""

import numpy as np
import pytest

from brainsliceplot.scripts.brainsliceplot import parser, read, run
from brainsliceplot.scripts.fs.colors import LOW, PALETTES, cmap
from brainsliceplot.scripts.fs.project import demo, normalize, prepare


def test_ink_stops_and_lightness():
    ink = cmap("ink")
    baseline = np.linspace(0, 0.108, 256)
    assert LOW == ["#f4f4f3", "#f0efe9"]
    for name in ("warm", "dab", "mako", "rocket"):
        np.testing.assert_array_equal(ink(baseline), cmap(name)(baseline))
    rgb = ink(np.linspace(0, 1, ink.N))[:, :3]
    assert np.all(np.diff(rgb, axis=0) <= 0)
    np.testing.assert_array_equal(rgb[-1], [0, 0, 0])
    gray = ink(np.linspace(0.20, 1, 512))[:, :3]
    np.testing.assert_allclose(gray[:, 0], gray[:, 2])
    np.testing.assert_allclose(gray[:, 1], gray[:, 2])


def test_ink_is_optional_and_sequential(tmp_path):
    assert normalize(demo("field"))["palette"] == "warm"
    assert normalize(demo("roi"))["palette"] == "rocket"
    data = tmp_path / "sample.tsv"
    data.write_text("roi_id\tbeta\n49\t-1\n50\t0.2\n", encoding="utf-8")
    signed = normalize(dict(kind="roi", atlas="@bn246", table=data.name, palette="ink"))
    with pytest.raises(ValueError, match="Signed"):
        prepare(signed, tmp_path)


def test_ink_html_and_replay(tmp_path):
    cli = parser()
    run(
        cli.parse_args(
            [
                "--demo",
                "roi",
                "--palette",
                "ink",
                "--planes",
                "coronal",
                "--formats",
                "html",
                "png",
                "--dpi",
                "64",
                "--out",
                str(tmp_path / "first"),
            ]
        )
    )
    page = (tmp_path / "first.html").read_text(encoding="utf-8")
    assert all(f">{v['name']}</button>" in page for v in PALETTES.values())
    assert page.index(">Ink black</button>") < page.index(">Amber red</button>")
    cfg = tmp_path / "first.resolved.json"
    assert read(cfg)["palette"] == "ink"
    run(
        cli.parse_args(
            [
                "--project",
                str(cfg),
                "--verify",
                str(tmp_path / "first.record.json"),
                "--out",
                str(tmp_path / "replay"),
                "--formats",
                "png",
            ]
        )
    )
    assert (tmp_path / "first.png").read_bytes() == (tmp_path / "replay.png").read_bytes()
