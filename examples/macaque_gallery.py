"""Build a self-contained scientific figure gallery from the renderer."""

from pathlib import Path
import argparse, base64, json, io
from brainsliceplot.scripts.fs.project import normalize, prepare, demo
from brainsliceplot.scripts.fs.draw import figure, plt
from brainsliceplot.scripts.fs.colors import PALETTES, cmap
from matplotlib.colors import to_hex


def pages_for_gallery():
    pages = []
    for name, style, edge, title, txt in [
        (
            "macaque",
            "fem",
            "tissue",
            "有限元",
            "颜色对应每个四面体的场值。灰色细线表示灰白质交界。",
        ),
        (
            "macaque-volume",
            "voxel",
            "tissue",
            "体素",
            "按 0.5 mm 体素中心所在四面体取值，保留方格轮廓。",
        ),
        ("macaque", "smooth", "atlas", "连续插值", "灰质和白质分别插值，叠加 CHARM 6 分区线。"),
        (
            "macaque-roi",
            "parcel",
            "atlas",
            "ROI 均值",
            "按三维分区取均值。浅灰为未分区组织，浅暖白线为分区边界。",
        ),
        (
            "macaque-roi",
            "parcel",
            "atlas",
            "多层 ROI",
            "展示 TI 的 8 层轴位切片。分区均值在各切片间保持一致。",
        ),
    ]:
        cfg = demo(name)
        args = f"--demo {name} --style {style} --boundary {edge}"
        if title == "多层 ROI":
            cfg["layout"].update(planes=["axial"], cuts=[5, 9, 13, 17, 21, 25, 29, 33], grid_cols=4)
            cfg["target"]["show"] = False
            args += " --planes axial --cuts 5 9 13 17 21 25 29 33 --grid-cols 4 --no-target"
        c = normalize(cfg | dict(style=style, boundary=edge))
        d, _ = prepare(c, Path.cwd())
        d["density"] = 20
        imgs = {}
        for key in PALETTES:
            fig = figure(d, c, key)
            b = io.BytesIO()
            fig.savefig(b, format="png", dpi=120)
            plt.close(fig)
            imgs[key] = base64.b64encode(b.getvalue()).decode()
        pages.append(dict(title=title, desc=txt, args=args, imgs=imgs))
        print(title, flush=True)
    return pages


TEMPLATE = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>BrainSlicePlot · 猕猴脑切片</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#182526;background:#f4f5f3;font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei",sans-serif}
main{max-width:1480px;margin:0 auto;padding:24px clamp(10px,3vw,44px)}
header,.grp,nav,.foot{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
header,nav,.foot{justify-content:space-between}
h1{font-size:24px;line-height:1.25;margin:0;font-weight:650;letter-spacing:-.02em}
header p{font-size:14px;color:#526463;margin:4px 0 0}
.brand{color:#1b6265;font-weight:650;font-size:15px;letter-spacing:.02em}
nav{margin:20px 0 12px;gap:12px}
button,a{font:inherit;border:1px solid #cdd6d4;color:#304642;display:inline-flex;align-items:center;border-radius:6px;cursor:pointer;background:white;padding:6px 11px;gap:6px;text-decoration:none;font-size:14px}
button:hover,a:hover{border-color:#1a7374}
button[aria-pressed="true"]{color:#fff;background:#194b49;border-color:#194b49}
i{width:26px;height:12px;border-radius:2px;display:block;outline:1px solid #b9c3bf7a}
figure{margin:0;background:white;border:1px solid #dce0dd;overflow:hidden;border-radius:7px}
figure>img{width:100%;height:auto;display:block;max-height:75vh;object-fit:contain}
figcaption{padding:12px 20px;border-top:1px solid #e4eae8;color:#334845}
.foot{margin-top:16px;color:#4f625f;align-items:baseline;font-size:13px}
code{display:block;background:#e8eeeb;border-radius:5px;padding:11px;overflow-wrap:anywhere;margin-top:9px;font:13px/1.5 Consolas,monospace}
details{margin-top:10px;color:#305352}summary{cursor:pointer;display:list-item;font-size:14px}
@media print{nav,details,header a{display:none}body{background:white}main{padding:0}figure>img{max-height:none}}
</style></head><body><main>
<header><div><div class="brand">BrainSlicePlot &nbsp; / &nbsp; NMT v2.0</div>
<h1>猕猴脑切片 · 左侧 13m</h1>
<p>CHARM 6 &nbsp;·&nbsp; 0.5 mm &nbsp;·&nbsp; 对称模板 &nbsp;·&nbsp; 简化头模型示例</p></div>
<a id="download" download>下载当前 PNG ↓</a></header>
<nav><div class="grp" id="styles" role="group" aria-label="切片类型"></div><div class="grp" id="palettes" role="group" aria-label="配色"></div></nav>
<figure><img id="plot" alt="猕猴脑电场切片"><figcaption id="desc" aria-live="polite"></figcaption></figure>
<div class="foot"><span>TI 为最大包络调制幅值，tACS 为同相合成场强。场值来自独立示例计算，未使用参考图的仿真数据。</span>
<span>电场 0–0.60 V/m &nbsp; · &nbsp; ROI 0–0.50 V/m</span></div>
<details><summary>查看复现命令</summary><code id="cmd"></code></details>
</main><script>
const pages=__PAGES__,colors=__COLORS__,el=id=>document.getElementById(id)
let active=0,palette="warm"
function button(parent,id,title,gradient,fn){
 const b=document.createElement('button')
 b.type='button'
 b.dataset.option=String(id)
 if(gradient){const sw=document.createElement('i');sw.style.background=gradient;b.append(sw)}
 b.append(document.createTextNode(title))
 b.onclick=()=>{fn();update()}
 el(parent).append(b)
}
pages.forEach((page,index)=>button('styles',index,page.title,null,()=>active=index))
Object.entries(colors).forEach(([id,c])=>button('palettes',id,c.name,c.gradient,()=>palette=id))
function select(group,value){
 for(const b of el(group).children)b.setAttribute('aria-pressed',String(b.dataset.option===String(value)))
}
function update(){
 const p=pages[active]
 select('styles',active);select('palettes',palette)
 el('plot').src='data:image/png;base64,'+p.imgs[palette]
 el('plot').alt=p.title+' · '+colors[palette].name
 el('download').href=el('plot').src
 el('download').download='Macaque_'+(active+1)+'_'+palette+'.png'
 el('desc').textContent=p.desc
 el('cmd').textContent='python -m brainsliceplot '+p.args+' --palette '+palette+' --dpi 120 --out figures/macaque_'+(active+1)+'_'+palette
}
update()
</script></body></html>"""


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=Path("BrainSlicePlot_Macaque.html"))
    args = cli.parse_args()
    if args.out.exists() or args.out.is_symlink():
        cli.error("Choose a new output path.")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    pages = pages_for_gallery()
    palette = {
        k: dict(
            name=v["name"],
            gradient="linear-gradient(90deg,"
            + ",".join(to_hex(cmap(k)(x / 10)) for x in range(11))
            + ")",
        )
        for k, v in PALETTES.items()
    }
    args.out.write_text(
        TEMPLATE.replace("__PAGES__", json.dumps(pages, ensure_ascii=False)).replace(
            "__COLORS__", json.dumps(palette)
        ),
        encoding="utf8",
    )


if __name__ == "__main__":
    main()
