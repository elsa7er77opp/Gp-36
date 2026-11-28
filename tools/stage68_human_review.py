"""Build the local human-review page for valfix1 (rule in STATUS 2026-11-28, Ahmed chose "Human check borderline").

Items: pothole borderline set (pass 1 or pass B = U, or the passes disagree), the 40 Avetrana speed_bump GT boxes, and a
hidden control sample of 50 AI-agreed pothole items (seed 6870). One random order (seed 6871); no AI verdicts shown.
Output: review/stage65/valfix1/human_review/ (review.html, img/, items.csv with the hidden key). Images stay local.
Run: venv\\Scripts\\python.exe tools\\stage68_human_review.py
"""
import csv
import json
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import stage68_valfix1 as V  # noqa: E402

OUT = V.OUT / "human_review"


def rd(name, key):
    with open(V.OUT / name) as f:
        return {r[key]: r for r in csv.DictReader(f)}


def main():
    cands = rd("candidates.csv", "cid")
    p1 = {k: r["verdict"] for k, r in rd("claude_decisions_pass1.csv", "cid").items()}
    pb = {k: r["verdict"] for k, r in rd("claude_decisions_passb.csv", "rid").items()}
    m = {k: r["cid"] for k, r in rd("passb_map.csv", "rid").items()}
    pbc = {m[r]: v for r, v in pb.items()}
    border, agreed = [], []
    for cid, vb in pbc.items():
        va = p1[cid]
        if va == "U" or vb == "U" or (va == "P") != (vb == "P"):
            border.append(cid)
        else:
            agreed.append(cid)
    bumps = [c for c, r in cands.items() if r["cls"] == "1" and r["is_gt"] == "1"]
    ctrl = random.Random(6870).sample(sorted(agreed), 50)
    items = [(c, "borderline") for c in border] + [(c, "bump_gt") for c in bumps] + [(c, "control") for c in ctrl]
    random.Random(6871).shuffle(items)
    (OUT / "img").mkdir(parents=True, exist_ok=True)
    rows, js = [], []
    for k, (cid, group) in enumerate(items):
        r = cands[cid]
        hid = f"h{k:04d}"
        b = [float(r[q]) for q in ("x1", "y1", "x2", "y2")]
        im = Image.open(V.VAL_IMG / f"{r['stem']}.jpg").convert("RGB")
        ctx = im.copy()
        ImageDraw.Draw(ctx).rectangle([b[0] - 3, b[1] - 3, b[2] + 3, b[3] + 3], outline=(255, 230, 0), width=2)
        ctx.save(OUT / "img" / f"{hid}_ctx.jpg", quality=85)
        if group == "bump_gt":
            w = max((b[2] - b[0]) * 1.4, 200)
            h = w * 0.55
        else:
            w = h = max(3 * max(b[2] - b[0], b[3] - b[1]), 120)
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        x0, y0 = max(0, min(im.width - w, cx - w / 2)), max(0, min(im.height - h, cy - h / 2))
        cw = 640
        crop = im.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((cw, int(cw * h / w)), Image.LANCZOS)
        s = cw / w
        ImageDraw.Draw(crop).rectangle([(b[0] - x0) * s - 4, (b[1] - y0) * s - 4, (b[2] - x0) * s + 4, (b[3] - y0) * s + 4],
                                       outline=(255, 230, 0), width=2)
        crop.save(OUT / "img" / f"{hid}_crop.jpg", quality=90)
        kind = "speed_bump" if r["cls"] == "1" else "pothole"
        js.append({"id": hid, "kind": kind})
        rows.append({"hid": hid, "cid": cid, "group": group, "kind": kind, "stem": r["stem"], "pass1": p1.get(cid, ""),
                     "passB": pbc.get(cid, "")})
    with open(OUT / "items_key_DO_NOT_OPEN_BEFORE_REVIEW.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    html = (ROOT / "tools/stage68_human_review_template.html").read_text(encoding="utf-8")
    (OUT / "review.html").write_text(html.replace("__ITEMS__", json.dumps(js)), encoding="utf-8")
    print("items", len(items), {g: sum(1 for _, x in items if x == g) for g in ("borderline", "bump_gt", "control")})


if __name__ == "__main__":
    main()
