"""The five sequential palettes and their CLI, project and HTML entry points."""

import numpy as np
import pytest

from brainsliceplot.scripts.brainsliceplot import parser, read, run
from brainsliceplot.scripts.fs.colors import LOW, PALETTES, cmap
from brainsliceplot.scripts.fs.project import demo, normalize, prepare

KEYS = ("warm", "dab", "mako", "rocket", "ink")


def test_palette_choices_and_defaults():
    assert tuple(PALETTES) == KEYS
    cli = parser()
    assert "{" + ",".join(KEYS) + "}" in cli.format_help()
    for key in KEYS:
        assert cli.parse_args(["--demo", "field", "--palette", key]).palette == key
        assert normalize(demo("field") | {"palette": key})["palette"] == key
    assert normalize(demo("field"))["palette"] == "warm"
    assert normalize(demo("roi"))["palette"] == "rocket"
    with pytest.raises(SystemExit):
        cli.parse_args(["--demo", "field", "--palette", "unknown"])
    with pytest.raises(ValueError, match="Invalid palette"):
        normalize(demo("roi") | {"palette": "unknown"})
    with pytest.raises(ValueError, match="Unknown palette"):
        cmap("unknown")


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


@pytest.mark.parametrize("palette", KEYS)
def test_reject_negative_values(tmp_path, palette):
    data = tmp_path / "sample.tsv"
    data.write_text("roi_id\tbeta\n49\t-1\n50\t0.2\n", encoding="utf-8")
    signed = normalize(dict(kind="roi", atlas="@bn246", table=data.name, palette=palette))
    with pytest.raises(ValueError, match="nonnegative"):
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
    assert page.count("</button>") == page.count("<img ") == 5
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
