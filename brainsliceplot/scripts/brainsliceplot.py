"""BrainSlicePlot • reproducible brain section figures from existing data, no simulation."""

from pathlib import Path
import argparse
import base64
import csv
import hashlib
import html
import importlib.metadata
import io
import json
import platform
import shutil
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VERSION = "1.2.0"


def read(path):
    def unique(pairs):
        x = dict(pairs)
        if len(pairs) != len(x):
            raise ValueError("Duplicate keys in a JSON object.")
        return x

    return json.loads(
        path.read_text(encoding="utf-8-sig"),
        object_pairs_hook=unique,
        parse_constant=lambda x: float("nan"),
    )


def write(path, payload):
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf8"
    )


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inspect(path):
    import numpy as np

    if path.suffix.lower() in (".msh", ".vtk"):
        import meshio

        mesh = meshio.read(path, file_format="gmsh" if path.suffix.lower() == ".msh" else "vtk")
        print(
            "Cell fields",
            {k: v["tetra"].shape for k, v in mesh.cell_data_dict.items() if "tetra" in v},
        )
        print("Node fields (unsupported)", list(mesh.point_data))
    elif path.suffix.lower() == ".vtu":
        import pyvista as pv

        mesh = pv.read(path)
        print("Cell fields", {k: v.shape for k, v in mesh.cell_data.items()})
        print("Node fields (unsupported)", list(mesh.point_data))
    elif path.suffix.lower() == ".npz":
        with np.load(path, allow_pickle=False) as data:
            print({k: v.shape for k, v in data.items()})
    elif path.suffix.lower() in (".tsv", ".csv"):
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = csv.reader(f, delimiter="\t" if path.suffix.lower() == ".tsv" else ",")
            print("Columns", next(rows, []), "rows", sum(bool(r) for r in rows))
    else:
        if __package__:
            from .fs.lines import read_img
        else:
            from fs.lines import read_img
        from nibabel import aff2axcodes

        f = read_img(path)
        print(
            "3D shape",
            f.shape,
            "voxel sizes",
            f.header.get_zooms(),
            "voxel axes",
            aff2axcodes(f.affine),
        )
        print("Affine", f.affine, sep="\n")


def copy_runtime(dest):
    """Copy only the plotting runtime and reference assets, no account state or project data."""
    if ROOT in dest.resolve().parents or ROOT == dest.resolve():
        raise ValueError("Choose a directory outside the renderer.")
    if dest.exists():
        raise ValueError("Choose a new runtime folder.")
    for sub in ("scripts", "assets", "references"):
        shutil.copytree(
            ROOT / sub,
            dest / sub,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"),
        )
    print(dest.resolve())


def parser():
    if __package__:
        from .fs.macaque import EXAMPLES
    else:
        from fs.macaque import EXAMPLES
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", action="version", version="BrainSlicePlot " + VERSION)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--demo", choices=["field", "example", "roi", "roi-gm", *EXAMPLES])
    g.add_argument("--project", type=Path)
    g.add_argument("--inspect", type=Path)
    g.add_argument(
        "--export-runtime",
        type=Path,
        help="Copy the independent offline renderer to a new directory.",
    )
    p.add_argument(
        "--out", type=Path, help="Output stem in a project directory, without an extension."
    )
    p.add_argument(
        "--force", action="store_true", help="Replace matching plot files, never source files."
    )
    p.add_argument(
        "--verify", type=Path, help="Require matching data, renderer and assets from this record."
    )
    p.add_argument(
        "--dry-run", action="store_true", help="Check inputs and compute limits without rendering."
    )
    p.add_argument(
        "--species", choices=["human", "macaque"], help="Display defaults only. No registration."
    )
    p.add_argument("--voxel-mm", type=float, help="Sampling pitch in mm.")
    p.add_argument("--bar-mm", type=float, help="Physical scale bar length in mm.")
    p.add_argument("--style", choices=["parcel", "fem", "smooth", "voxel"])
    p.add_argument("--boundary", choices=["none", "tissue", "atlas", "shared", "custom"])
    p.add_argument("--palette", choices=[*read(ROOT / "assets" / "palettes.json"), "balance"])
    p.add_argument("--vmax", type=float)
    p.add_argument("--xyz", type=float, nargs=3, metavar=("X", "Y", "Z"))
    p.add_argument("--dpi", type=int)
    p.add_argument("--formats", nargs="+", choices=["png", "pdf", "svg", "html"])
    p.add_argument("--planes", nargs="+", choices=["coronal", "axial", "sagittal"])
    p.add_argument("--orientation", choices=["reference", "neurological", "radiological"])
    p.add_argument("--exact", action=argparse.BooleanOptionalAction)
    p.add_argument(
        "--cuts", type=float, nargs="+", help="Parallel ROI cuts in mm. Select one plane."
    )
    p.add_argument("--sheet-row", type=int)
    p.add_argument("--grid-cols", type=int)
    p.add_argument("--line-color")
    p.add_argument("--line-width", type=float)
    p.add_argument("--line-alpha", type=float)
    p.add_argument("--target-color")
    p.add_argument(
        "--target-id", type=int, nargs="+", help="Replace the target with atlas label IDs."
    )
    p.add_argument("--target-name", help="Legend text for the selected target.")
    p.add_argument("--target", action=argparse.BooleanOptionalAction)
    return p


def web(d, c, path):
    if __package__:
        from .fs.draw import figure, plt
    else:
        from fs.draw import figure, plt
    if __package__:
        from .fs.colors import PALETTES
    else:
        from fs.colors import PALETTES
    # No input paths, source images or arbitrary user strings in JavaScript.
    names = [c["palette"]] + [
        k for k in PALETTES if k != c["palette"] and c["palette"] != "balance"
    ]
    imgs = []
    buttons = []
    for i, key in enumerate(names):
        f = figure(d, c, key)
        buf = io.BytesIO()
        f.savefig(buf, format="png", dpi=110 if len(d["rows"]) <= 3 else 90)
        plt.close(f)
        url = base64.b64encode(buf.getvalue()).decode("ascii")
        name = PALETTES.get(key, {"name": "Balance"})["name"]
        buttons.append(
            f'<button aria-pressed="{str(i == 0).lower()}" onclick="pick({i})">{name}</button>'
        )
        hide = "" if i == 0 else "hidden"
        imgs.append(f'<img {hide} alt="{name}" src="data:image/png;base64,{url}">')
    title = html.escape(c["title"])
    path.write_text(
        """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>BrainSlicePlot · """
        + title
        + """</title><style>body{max-width:1520px;margin:14px auto;
    font:16px Arial,'Microsoft YaHei',sans-serif;color:#173a3a;padding:0 14px}
    header{display:flex;align-items:center;flex-wrap:wrap;gap:8px;padding:12px 0;border-bottom:
    1px solid #dce5e3}b{margin-right:auto}button,a{font:inherit;color:inherit;background:white;
    border-radius:8px;border:1px solid #cbd8d3;padding:8px 12px;cursor:pointer;text-decoration:none}
    button[aria-pressed=true]{background:#164e49;color:white}img{width:100%;height:auto}
    @media print{header{display:none}}</style><header><b>BrainSlicePlot</b>"""
        + "".join(buttons)
        + """
    <a download="preview.png" id="save">保存预览 PNG</a></header>"""
        + "".join(imgs)
        + """
    <script>function pick(i){document.querySelectorAll('button').forEach((b,j)=>b.setAttribute('aria-pressed',i===j));
    document.querySelectorAll('img').forEach((im,j)=>{im.hidden=i!==j;if(i===j)document.getElementById('save').href=im.src})}pick(0)</script></html>""",
        encoding="utf8",
    )


def run(args):
    if args.export_runtime:
        return copy_runtime(args.export_runtime)
    if args.inspect:
        return inspect(args.inspect)
    if __package__:
        from .fs.project import normalize, prepare, demo, portable_paths, resolve
    else:
        from fs.project import normalize, prepare, demo, portable_paths, resolve
    if args.project:
        src = read(args.project)
        base = args.project.resolve().parent
    else:
        src = demo(args.demo, args.species)
        base = Path.cwd()
    if not isinstance(src, dict):
        raise ValueError("Supply one JSON project object.")
    if args.target_id:
        prior = src.get("target", {})
        src["target"] = {
            **{k: prior[k] for k in ("width", "halo", "color", "outline") if k in prior},
            "labels": args.target_id,
            "show": True,
        }
        if args.demo and src.get("kind") != "roi":
            src["title"] = "Orthogonal sections"
    if (args.target_id or args.xyz) and src.get(
        "title"
    ) == "Orthogonal sections through left area 13m":
        src["title"] = "Orthogonal sections"
    for k in (
        "species",
        "voxel_mm",
        "style",
        "palette",
        "boundary",
        "xyz",
        "dpi",
        "formats",
        "vmax",
        "exact",
    ):
        if getattr(args, k) is not None:
            src[k] = getattr(args, k)
    for dest, pairs in [
        (
            "layout",
            {
                "planes": "planes",
                "orientation": "orientation",
                "cuts": "cuts",
                "sheet_row": "sheet_row",
                "grid_cols": "grid_cols",
                "bar_mm": "bar_mm",
            },
        ),
        ("target", {"color": "target_color", "show": "target", "name": "target_name"}),
        ("line", {"color": "line_color", "alpha": "line_alpha", "width": "line_width"}),
    ]:
        for k, flag in pairs.items():
            val = getattr(args, flag)
            if val is not None:
                src.setdefault(dest, {})[k] = val
    c = normalize(src)
    d, inputs = prepare(c, base)
    d["density"] = 20 if c["species"] == "macaque" else 11
    if not args.out and not args.dry_run:
        raise ValueError("Specify --out with an output stem.")
    out = (args.out or Path("check")).resolve()
    prefix = out.name
    if out.is_dir():
        raise ValueError("--out must be a filename stem, not an existing directory.")
    saved = portable_paths(c, base, out.parent)
    _, replay = resolve(saved, out.parent)
    hashes = {item: digest(p) for item, p in replay.items()}
    renderer = [*sorted((HERE / "fs").glob("*.py")), Path(__file__), ROOT / "assets/palettes.json"]
    if c["kind"] == "demo":
        renderer += sorted((ROOT / "assets/demo").glob("*.npz"))
    files = {p.relative_to(ROOT).as_posix(): digest(p) for p in renderer}
    if args.verify:
        prev = read(args.verify)
        if sorted(prev["inputs"].values()) != sorted(hashes.values()) or prev["renderer"] != files:
            raise ValueError(
                "Input or renderer fingerprints changed. Review the files before exporting."
            )
    versions = {}
    for pkg in (
        "matplotlib",
        "numpy",
        "nibabel",
        "scipy",
        "shapely",
        "numba",
        "meshio",
        "pyvista",
        "vtk",
        "pillow",
    ):
        try:
            versions[pkg] = importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError:
            pass
    report = dict(
        version=VERSION,
        python=platform.python_version(),
        platform=platform.system(),
        packages=versions,
        inputs=hashes,
        renderer=files,
        species=c["species"],
        space=d.get("space"),
        voxel_mm=c["voxel_mm"],
        rows=d["rows"],
        xyz_mm=c["xyz"],
        unit=c["unit"],
        limits=d["limits"],
        display=d["range"],
        messages=d["messages"],
        target_visible_in=d.get("visible", []),
        valid_parcels=d.get("coverage", []),
    )
    if "tiles" in d:
        report.update(
            cuts=c["layout"]["cuts"],
            sheet_measure=d["rows"][c["layout"]["sheet_row"] - 1],
            displayed_ids=d["seen_ids"],
        )
    print(
        json.dumps(
            {k: v for k, v in report.items() if k not in ("packages", "renderer", "inputs")},
            ensure_ascii=False,
        )
    )
    if args.dry_run:
        return
    if __package__:
        from .fs.draw import figure, plt
    else:
        from fs.draw import figure, plt
    stems = [*c["formats"], "resolved.json", "record.json"]
    if "table" in d:
        stems.append("roi.csv")

    def file(folder, ext):
        return folder / (prefix + "." + ext)

    sources = {*inputs.values(), *(p.resolve() for p in (args.project, args.verify) if p)}
    for ext in stems:
        p = file(out.parent, ext)
        if p.resolve() in sources or p.is_symlink():
            raise ValueError("Refusing to overwrite an input or symlink.")
        if p.exists() and not args.force:
            raise FileExistsError(f"{p} exists. Choose a fresh output stem or --force.")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder = Path(tmp)
        write(file(folder, "resolved.json"), saved)
        if "table" in d:
            with file(folder, "roi.csv").open("w", encoding="utf-8-sig", newline="") as fp:
                csv.writer(fp).writerows(d["table"])
        fig = None
        for ext in c["formats"]:
            target = file(folder, ext)
            if ext == "html":
                web(d, c, target)
                continue
            if fig is None:
                fig = figure(d, c)
            fig.savefig(
                target,
                format=ext,
                dpi=c["dpi"],
                metadata={"Title": c["title"], "Creator": "BrainSlicePlot " + VERSION},
            )
        if fig is not None:
            plt.close(fig)
        report["outputs"] = {f.name: digest(f) for f in sorted(folder.iterdir())}
        write(file(folder, "record.json"), report)
        for ext in stems:
            p = file(out.parent, ext)
            file(folder, ext).replace(p)
            print(p)


def main():
    cli = parser()
    try:
        run(cli.parse_args())
    except (ValueError, TypeError, KeyError, IndexError, ImportError, OSError, RuntimeError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
