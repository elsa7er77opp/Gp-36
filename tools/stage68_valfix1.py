"""valfix1: relabel the 763 Avetrana images of CARD v4 VAL to POTHOLE_LABEL_DEFINITION_v1 (AI review by Claude).

Owner approval 2026-11-26 19:59 (review/plan_W10/PROMPT_VAL_RELABEL.md). VAL only; the test folder is never opened.
Original data/road_hazards_card_v4 is read-only here. New version: data/road_hazards_card_v4_valfix1/.

Steps (each writes into review/stage65/valfix1/):
  infer     CPU inference of the candidate models on the Avetrana val images (conf >= 0.10)        -> preds_<model>.csv
  cluster   union of all predictions + existing GT, same class, greedy IoU >= 0.5 clusters        -> candidates.csv
  sheets    numbered crop sheets in a random order (seed 68), no confidence, no model name, no GT/pred source
            + road-band sheets of every image with all candidates outlined (for missed potholes)
  selfcheck sheets for a random 10 % of candidates in a new shuffled order (seed 6868)
  build     new val version from decisions (labels only; images hard-linked)                       -> data/road_hazards_card_v4_valfix1
Run with the main venv: venv\\Scripts\\python.exe tools\\stage68_valfix1.py <step>
"""
from __future__ import annotations

import csv
import json
import os
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/road_hazards_card_v4"
VAL_IMG, VAL_LAB = SRC / "images/val", SRC / "labels/val"
OUT = ROOT / "review/stage65/valfix1"
NEW = ROOT / "data/road_hazards_card_v4_valfix1"
MODELS = {  # name used only inside files; never drawn on the review sheets
    "m_base": "runs/detect/card_C_11n_tgt_s0/weights/best.pt",
    "m_e1": "runs/detect/card_C_11n_tgt_scale09_s0/weights/best.pt",
    "m_e2": "runs/detect/card_C_11n_tgt_bg_s0/weights/best.pt",
    "m_t1": "runs/detect/card_C_11n_tgt_sb15_s0/weights/best.pt",
    "m_t2": "runs/detect/card_C_11n_tgt_hrp_s0/weights/best.pt",
}
CONF = 0.10
NAMES = {0: "pothole", 1: "speed_bump"}
BAND = (0.48, 0.82)          # road band (fraction of image height) shown on the full-image sheets


def guard():
    for p in (VAL_IMG, VAL_LAB):
        assert "test" not in str(p).lower().replace("\\", "/").split("/")[-1], p


def avetrana_images():
    return sorted(p for p in VAL_IMG.glob("*.jpg") if "__avetrana" in p.name)


def read_gt(stem):
    f = VAL_LAB / f"{stem}.txt"
    rows = []
    if f.exists():
        for line in f.read_text().split("\n"):
            if line.strip():
                c, x, y, w, h = line.split()
                rows.append((int(c), float(x), float(y), float(w), float(h)))
    return rows


def xywhn_to_xyxy(x, y, w, h, W, H):
    return ((x - w / 2) * W, (y - h / 2) * H, (x + w / 2) * W, (y + h / 2) * H)


def iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / u if u > 0 else 0.0


def step_infer():
    guard()
    from ultralytics import YOLO
    OUT.mkdir(parents=True, exist_ok=True)
    imgs = avetrana_images()
    assert len(imgs) == 763, len(imgs)
    info = {}
    for name, w in MODELS.items():
        dst = OUT / f"preds_{name}.csv"
        if dst.exists():
            print("exists", dst)
            continue
        model = YOLO(str(ROOT / w))
        rows = []
        for k in range(0, len(imgs), 16):
            for r in model.predict([str(p) for p in imgs[k:k + 16]], imgsz=960, conf=CONF, iou=0.7, max_det=300,
                                   device="cpu", verbose=False):
                stem = Path(r.path).stem
                for b, c, s in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist(), r.boxes.conf.tolist()):
                    rows.append([stem, int(c), round(s, 4)] + [round(v, 1) for v in b])
        with open(dst, "w", newline="") as f:
            wr = csv.writer(f)
            wr.writerow(["stem", "cls", "conf", "x1", "y1", "x2", "y2"])
            wr.writerows(rows)
        info[name] = {"weights": w, "predictions": len(rows)}
        print(name, len(rows), flush=True)
    (OUT / "infer_info.json").write_text(json.dumps({"conf": CONF, "imgsz": 960, "iou": 0.7, "device": "cpu",
                                                     "images": len(imgs), "models": info}, indent=1))


def step_cluster():
    imgs = avetrana_images()
    W, H = Image.open(imgs[0]).size
    boxes = {}   # stem -> list of (cls, xyxy, source)
    for p in imgs:
        boxes[p.stem] = [(c, xywhn_to_xyxy(x, y, w, h, W, H), "gt") for c, x, y, w, h in read_gt(p.stem)]
    for name in MODELS:
        with open(OUT / f"preds_{name}.csv") as f:
            for r in csv.DictReader(f):
                boxes[r["stem"]].append((int(r["cls"]), tuple(float(r[k]) for k in ("x1", "y1", "x2", "y2")), name))
    cands = []
    for stem, bl in boxes.items():
        # GT first, then predictions: each box joins the first cluster (same class) with IoU >= 0.5 to its seed box
        bl = sorted(bl, key=lambda t: t[2] != "gt")
        clusters = []
        for c, b, src in bl:
            for cl in clusters:
                if cl["cls"] == c and iou(cl["box"], b) >= 0.5:
                    cl["src"].append(src)
                    break
            else:
                clusters.append({"cls": c, "box": b, "src": [src], "seed": src})
        for cl in clusters:
            cands.append({"stem": stem, "cls": cl["cls"], "x1": round(cl["box"][0], 1), "y1": round(cl["box"][1], 1),
                          "x2": round(cl["box"][2], 1), "y2": round(cl["box"][3], 1), "is_gt": int(cl["seed"] == "gt"),
                          "n_models": len({s for s in cl["src"] if s != "gt"}), "sources": "|".join(sorted(set(cl["src"])))})
    rng = random.Random(68)
    order = list(range(len(cands)))
    rng.shuffle(order)
    for k, i in enumerate(order):
        cands[i]["cid"] = f"c{k:05d}"      # review number = random order
    cands.sort(key=lambda c: c["cid"])
    with open(OUT / "candidates.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(cands[0].keys()))
        wr.writeheader()
        wr.writerows(cands)
    n_gt = sum(c["is_gt"] for c in cands)
    print(f"{len(cands)} candidates ({n_gt} seeded by GT, {len(cands) - n_gt} model-only); per class",
          {NAMES[k]: sum(1 for c in cands if c["cls"] == k) for k in NAMES})


def font(sz):
    try:
        return ImageFont.truetype("arial.ttf", sz)
    except OSError:
        return ImageFont.load_default()


def crop_tile(im, b, tile=200):
    W, H = im.size
    bw, bh = b[2] - b[0], b[3] - b[1]
    side = max(3 * max(bw, bh), 96)
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    x0, y0 = max(0, min(W - side, cx - side / 2)), max(0, min(H - side, cy - side / 2))
    c = im.crop((int(x0), int(y0), int(x0 + side), int(y0 + side))).resize((tile, tile), Image.LANCZOS)
    s = tile / side
    d = ImageDraw.Draw(c)
    d.rectangle([(b[0] - x0) * s - 1, (b[1] - y0) * s - 1, (b[2] - x0) * s + 1, (b[3] - y0) * s + 1],
                outline=(255, 230, 0), width=1)
    return c


def make_sheets(cands, folder, prefix, per=30, cols=6, tile=200):
    folder.mkdir(parents=True, exist_ok=True)
    cache = {}
    f_lab = font(15)
    for s in range(0, len(cands), per):
        part = cands[s:s + per]
        rows = (len(part) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * tile, rows * (tile + 20)), (30, 30, 30))
        d = ImageDraw.Draw(sheet)
        for k, c in enumerate(part):
            if c["stem"] not in cache:
                cache = {c["stem"]: Image.open(VAL_IMG / f"{c['stem']}.jpg").convert("RGB")}
            t = crop_tile(cache[c["stem"]], [float(c[k2]) for k2 in ("x1", "y1", "x2", "y2")], tile)
            x, y = (k % cols) * tile, (k // cols) * (tile + 20)
            sheet.paste(t, (x, y + 20))
            d.text((x + 4, y + 2), f"{c['cid']} {'P' if int(c['cls']) == 0 else 'B'}", fill=(255, 255, 255), font=f_lab)
        sheet.save(folder / f"{prefix}_{s // per:03d}.jpg", quality=92)
    return (len(cands) + per - 1) // per


def load_cands():
    with open(OUT / "candidates.csv") as f:
        return list(csv.DictReader(f))


def step_sheets():
    cands = load_cands()
    n = make_sheets(cands, OUT / "sheets_cand", "cand")
    print("candidate sheets", n)
    # road-band sheets: every image, all candidates outlined (thin cyan), x grid every 100 px for locating misses
    imgs = avetrana_images()
    by = {}
    for c in cands:
        by.setdefault(c["stem"], []).append(c)
    folder = OUT / "sheets_band"
    folder.mkdir(parents=True, exist_ok=True)
    W, H = Image.open(imgs[0]).size
    y0, y1 = int(BAND[0] * H), int(BAND[1] * H)
    per = 6
    f_lab = font(16)
    index = []
    for s in range(0, len(imgs), per):
        part = imgs[s:s + per]
        sheet = Image.new("RGB", (W, len(part) * (y1 - y0 + 22)), (30, 30, 30))
        d = ImageDraw.Draw(sheet)
        for k, p in enumerate(part):
            band = Image.open(p).convert("RGB").crop((0, y0, W, y1))
            bd = ImageDraw.Draw(band)
            for gx in range(100, W, 100):
                bd.line([(gx, 0), (gx, 6)], fill=(255, 0, 255), width=1)
                bd.line([(gx, y1 - y0 - 7), (gx, y1 - y0)], fill=(255, 0, 255), width=1)
            for c in by.get(p.stem, []):
                bx = [float(c[k2]) for k2 in ("x1", "y1", "x2", "y2")]
                bd.rectangle([bx[0] - 2, bx[1] - y0 - 2, bx[2] + 2, bx[3] - y0 + 2], outline=(0, 255, 255), width=1)
            yy = k * (y1 - y0 + 22)
            d.text((4, yy + 2), f"img {s + k:03d}  {p.stem[-30:]}", fill=(255, 255, 255), font=f_lab)
            sheet.paste(band, (0, yy + 22))
            index.append({"img_no": s + k, "stem": p.stem, "sheet": s // per, "row": k})
        sheet.save(folder / f"band_{s // per:03d}.jpg", quality=92)
    with open(OUT / "band_index.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["img_no", "stem", "sheet", "row"])
        wr.writeheader()
        wr.writerows(index)
    print("band sheets", (len(imgs) + per - 1) // per, "band y", y0, y1)


def step_selfcheck():
    cands = load_cands()
    rng = random.Random(6868)
    pick = rng.sample(cands, k=round(0.10 * len(cands)))
    rng.shuffle(pick)
    pick = [dict(c, cid=f"s{k:04d}", orig=c["cid"]) for k, c in enumerate(pick)]
    with open(OUT / "selfcheck_map.csv", "w", newline="") as f:      # opened only after the second pass is written
        wr = csv.writer(f)
        wr.writerow(["sid", "cid"])
        wr.writerows([[c["cid"], c["orig"]] for c in pick])
    n = make_sheets(pick, OUT / "sheets_selfcheck", "self")
    print("selfcheck items", len(pick), "sheets", n)


if __name__ == "__main__":
    if sys.argv[1] in ("infer", "cluster", "sheets", "selfcheck"):
        {"infer": step_infer, "cluster": step_cluster, "sheets": step_sheets, "selfcheck": step_selfcheck}[sys.argv[1]]()


# ---------------- pass B (owner choice 2026-11-28: higher-resolution review) ----------------
def crop_tile_hr(im, b, tile=240):
    """Native-resolution crop: side max(3x box, 120 px) shown at `tile` px (small boxes upscaled, never below native
    unless the box is > 80 px). Box drawn 2 px outside so the hole edge stays visible."""
    W, H = im.size
    side = max(3 * max(b[2] - b[0], b[3] - b[1]), 120)
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    x0, y0 = max(0, min(W - side, cx - side / 2)), max(0, min(H - side, cy - side / 2))
    c = im.crop((int(x0), int(y0), int(x0 + side), int(y0 + side))).resize((tile, tile), Image.LANCZOS)
    s = tile / side
    ImageDraw.Draw(c).rectangle([(b[0] - x0) * s - 3, (b[1] - y0) * s - 3, (b[2] - x0) * s + 3, (b[3] - y0) * s + 3],
                                outline=(255, 230, 0), width=1)
    return c


def sheets_hr(items, folder, prefix, per=24, cols=6, tile=240):
    folder.mkdir(parents=True, exist_ok=True)
    f_lab = font(15)
    for s in range(0, len(items), per):
        part = items[s:s + per]
        rows = (len(part) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * tile, rows * (tile + 20)), (30, 30, 30))
        d = ImageDraw.Draw(sheet)
        for k, c in enumerate(part):
            im = Image.open(VAL_IMG / f"{c['stem']}.jpg").convert("RGB")
            t = crop_tile_hr(im, [float(c[q]) for q in ("x1", "y1", "x2", "y2")], tile)
            x, y = (k % cols) * tile, (k // cols) * (tile + 20)
            sheet.paste(t, (x, y + 20))
            d.text((x + 4, y + 2), c["rid"], fill=(255, 255, 255), font=f_lab)
        sheet.save(folder / f"{prefix}_{s // per:03d}.jpg", quality=93)
    return (len(items) + per - 1) // per


def step_passb():
    cands = [c for c in load_cands() if c["cls"] == "0"]
    rng = random.Random(69)
    rng.shuffle(cands)
    items = [dict(c, rid=f"b{k:04d}") for k, c in enumerate(cands)]
    with open(OUT / "passb_map.csv", "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["rid", "cid"])
        wr.writerows([[c["rid"], c["cid"]] for c in items])
    print("pass B items", len(items), "sheets", sheets_hr(items, OUT / "sheets_passb", "pb"))


def step_passb_check():
    m = {}
    with open(OUT / "passb_map.csv") as f:
        m = {r["cid"]: r["rid"] for r in csv.DictReader(f)}
    cands = [c for c in load_cands() if c["cls"] == "0"]
    rng = random.Random(6969)
    pick = rng.sample(cands, k=round(0.10 * len(cands)))
    rng.shuffle(pick)
    items = [dict(c, rid=f"r{k:03d}", orig=m[c["cid"]]) for k, c in enumerate(pick)]
    with open(OUT / "passb_check_map.csv", "w", newline="") as f:     # read only after the re-check is written
        wr = csv.writer(f)
        wr.writerow(["chk", "rid"])
        wr.writerows([[c["rid"], c["orig"]] for c in items])
    print("re-check items", len(items), "sheets", sheets_hr(items, OUT / "sheets_passb_check", "pbc"))


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] in ("passb", "passb_check"):
    {"passb": step_passb, "passb_check": step_passb_check}[sys.argv[1]]()
