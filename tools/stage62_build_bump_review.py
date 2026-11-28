"""Stage 62: build a local review page for Vilnius speedbump boxes on images kept by the leak filter.

Read-only for data. Writes only to review/stage62/vilnius_bump_review/ and refuses to overwrite it.
Rule: review/clean_r2/STATUS_for_claude.md (Stage 62 - Vilnius speed-bump review rule).
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "review/stage62/vilnius_qa/filter_manifest.csv"
OUT = ROOT / "review/stage62/vilnius_bump_review"

PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Bump Review</title><style>
:root{--bg:#f6f6f3;--panel:#fff;--text:#20211f;--muted:#646860;--line:#d7d8d2;--accent:#176b5b}
@media (prefers-color-scheme:dark){:root{--bg:#171816;--panel:#22241f;--text:#eeeee9;--muted:#aaaea4;--line:#3b3e37;--accent:#62c7ad}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.4 system-ui,sans-serif}
main{max-width:1240px;margin:auto;padding:14px 16px}header,.bar,.actions{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
header{justify-content:space-between}h1{font-size:20px;margin:0}.muted{color:var(--muted)}progress{width:100%;height:8px;margin:10px 0}
.views{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:10px}figure{margin:0;background:var(--panel);border:1px solid var(--line);padding:6px;min-width:0}
figcaption{font-size:13px;color:var(--muted);margin-bottom:4px}img{display:block;width:100%;max-height:62vh;object-fit:contain}
button{font:inherit;min-height:40px;padding:7px 12px;border:1px solid var(--line);background:var(--panel);color:var(--text);border-radius:5px;cursor:pointer}
button.on{background:var(--accent);border-color:var(--accent);color:var(--bg)}.actions{margin:10px 0}.bar{justify-content:space-between}
@media(max-width:720px){.views{grid-template-columns:1fr}}</style></head><body><main>
<header><h1>Speed-bump review</h1><div class="muted" id="count"></div></header><progress id="prog"></progress>
<div class="views"><figure><figcaption>Full frame, box in yellow</figcaption><img id="ctx" alt="Full road frame with the reviewed box"></figure>
<figure><figcaption>Box close-up</figcaption><img id="crop" alt="Close-up of the reviewed box"></figure></div>
<div class="actions" id="acts"></div><div class="bar"><div><button id="prev">Back (←)</button> <button id="next">Next (→)</button> <button id="todo">Next undecided (N)</button></div>
<div><input id="file" type="file" accept=".csv" hidden><button id="imp">Import CSV</button> <button id="exp">Export CSV</button></div></div>
<p class="muted" id="msg">Raised needs visible height. Paint alone is flat. Use unsure when the image cannot settle it.</p>
</main><script>
const ITEMS=__ITEMS__,KEY="gp36_vilnius_bump_review_v1",OPTS=[["raised","1 Raised"],["flat","2 Flat paint"],["synthetic","3 Synthetic"],["unsure","4 Unsure"],["bad_box","5 Bad box"]];
const $=id=>document.getElementById(id);let saved={};try{saved=JSON.parse(localStorage.getItem(KEY)||"{}")}catch(e){}
let i=Math.max(0,ITEMS.findIndex(x=>!saved[x.box_id]));
function store(){try{localStorage.setItem(KEY,JSON.stringify(saved))}catch(e){$("msg").textContent="Browser storage is unavailable. Export often."}}
OPTS.forEach(([v,t])=>{const b=document.createElement("button");b.textContent=t;b.dataset.v=v;b.onclick=()=>decide(v);$("acts").append(b)});
function done(){return ITEMS.filter(x=>saved[x.box_id]).length}
function draw(){const x=ITEMS[i];$("ctx").src=x.context;$("crop").src=x.crop;$("count").textContent=`Box ${i+1} of ${ITEMS.length} · decided ${done()}`;$("prog").max=ITEMS.length;$("prog").value=done();document.querySelectorAll("#acts button").forEach(b=>b.classList.toggle("on",saved[x.box_id]===b.dataset.v))}
function go(n){i=Math.min(ITEMS.length-1,Math.max(0,n));draw()}
function decide(v){saved[ITEMS[i].box_id]=v;store();if(i<ITEMS.length-1)go(i+1);else draw()}
function nextTodo(){for(let k=1;k<=ITEMS.length;k++){const n=(i+k)%ITEMS.length;if(!saved[ITEMS[n].box_id])return go(n)}$("msg").textContent="All boxes are decided. Export the CSV."}
function exportCsv(){const r=["box_id,decision"].concat(ITEMS.filter(x=>saved[x.box_id]).map(x=>`${x.box_id},${saved[x.box_id]}`)).join("\r\n")+"\r\n";const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([r],{type:"text/csv"}));a.download="bump_review_decisions.csv";a.click();URL.revokeObjectURL(a.href);$("msg").textContent=`Exported ${done()} decisions.`}
$("prev").onclick=()=>go(i-1);$("next").onclick=()=>go(i+1);$("todo").onclick=nextTodo;$("exp").onclick=exportCsv;$("imp").onclick=()=>$("file").click();
$("file").onchange=async e=>{const ids=new Set(ITEMS.map(x=>x.box_id)),ok=new Set(OPTS.map(x=>x[0]));let n=0;for(const l of (await e.target.files[0].text()).split(/\r?\n/).slice(1)){const [b,d]=l.split(",");if(ids.has(b)&&ok.has(d)){saved[b]=d;n++}}store();draw();$("msg").textContent=`Imported ${n} decisions.`};
addEventListener("keydown",e=>{if(e.ctrlKey||e.metaKey||e.altKey)return;if(e.key>="1"&&e.key<="5")decide(OPTS[+e.key-1][0]);else if(e.key==="ArrowLeft")go(i-1);else if(e.key==="ArrowRight")go(i+1);else if(e.key.toLowerCase()==="n")nextTodo()});draw();
</script></body></html>
"""


def boxes():
    with open(MANIFEST, encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["status"] == "kept"]
    for r in sorted(rows, key=lambda x: (int(x["group"]), x["image"])):
        img = ROOT / r["image"]
        label = img.parents[1] / "labels" / (img.stem + ".txt")
        for n, line in enumerate(label.read_text(encoding="utf-8").splitlines()):
            t = line.split()
            if len(t) == 5 and t[0] == "2":
                yield r, img, n, tuple(map(float, t[1:]))


def main():
    if OUT.exists():
        sys.exit(f"BLOCKED: {OUT} already exists. Nothing was overwritten.")
    (OUT / "img").mkdir(parents=True)
    items, rows, last, frame = [], [], None, None
    for r, img, n, (x, y, w, h) in boxes():
        if img != last:
            with Image.open(img) as im:
                frame = im.convert("RGB")
            last = img
        bid = hashlib.sha1(f"{r['image']}#{n}".encode()).hexdigest()[:16]
        W, H = frame.size
        a = [(x - w / 2) * W, (y - h / 2) * H, (x + w / 2) * W, (y + h / 2) * H]
        mx, my = max(w * W * .2, 16), max(h * H * .35, 16)
        crop = frame.crop((max(0, int(a[0] - mx)), max(0, int(a[1] - my)), min(W, int(a[2] + mx)), min(H, int(a[3] + my))))
        crop.thumbnail((720, 520))
        ctx = frame.copy()
        ImageDraw.Draw(ctx).rectangle(a, outline="yellow", width=max(2, W // 320))
        ctx.thumbnail((860, 620))
        ctx.save(OUT / "img" / f"{bid}_ctx.jpg", quality=82)
        crop.save(OUT / "img" / f"{bid}_crop.jpg", quality=88)
        items.append({"box_id": bid, "context": f"img/{bid}_ctx.jpg", "crop": f"img/{bid}_crop.jpg"})
        rows.append({"box_id": bid, "image": r["image"], "label_line": n, "group": r["group"], "x": x, "y": y, "w": w, "h": h})
    with open(OUT / "review_items.csv", "w", encoding="utf-8", newline="") as f:
        c = csv.DictWriter(f, fieldnames=list(rows[0]))
        c.writeheader()
        c.writerows(rows)
    (OUT / "review.html").write_text(PAGE.replace("__ITEMS__", json.dumps(items, separators=(",", ":"))), encoding="utf-8")
    size = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print(json.dumps({"boxes": len(rows), "images": len({x["image"] for x in rows}), "groups": len({x["group"] for x in rows}), "bytes": size}))


if __name__ == "__main__":
    main()
