"""Stage 62 (L2) - read-only error analysis of saved VALIDATION predictions. No inference, no GPU, no training.

Input: review/stage61/audit/preds_val.csv (card_C_11n_tgt_s0, CARD v4 val, imgsz 960, conf 0.001, NMS 0.7, CPU).
Protocol: greedy same-class match at IoU 0.5, 101-point AP (tools/stage61_place_audit.py). These AP values are a
diagnostic and differ slightly from `yolo val` (official CARDVAL: runs/card_C_11n_tgt_s0_CARDVAL.txt).
Train labels are read only for box-geometry statistics. The test split is never opened.
Run: venv\\Scripts\\python.exe -B tools\\stage62_error_analysis.py
"""
import csv, json, sys, time
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from error_analysis import NAMES, iou, load_gt, sequence_of  # noqa: E402
from stage61_place_audit import ap50, place_of  # noqa: E402

DATA = Path("data/road_hazards_card_v4")
PREDS = Path("review/stage61/audit/preds_val.csv")
OUT = Path("review/stage62/error_analysis")
SIZE_BINS = [("small(<5%)", 0, .05), ("medium(5-12%)", .05, .12), ("large(>=12%)", .12, 9)]  # sqrt(box area/image area)
VPOS_BINS = [("upper(<0.5)", 0, .5), ("middle(0.5-0.7)", .5, .7), ("lower(>=0.7)", .7, 9)]   # box centre y / image h
LUMA_BINS = [("dark(<60)", 0, 60), ("dim(60-110)", 60, 110), ("normal(110-160)", 110, 160), ("bright(>=160)", 160, 999)]
SWEEP = np.round(np.arange(.05, .96, .05), 2)
N_BOOT, SEED = 500, 62


def bin_name(v, bins):
    return next(n for n, a, b in bins if a <= v < b)


def match(pc, pb, pf, gc, gb, thr=.5):
    """Greedy by confidence, same class. Returns matched GT index (-1 = none), best same-class IoU, best any-class IoU."""
    idx, best, anyb = -np.ones(len(pc), int), np.zeros(len(pc)), np.zeros(len(pc))
    used = np.zeros(len(gc), bool)
    M = iou(pb, gb) if len(pb) and len(gb) else np.zeros((len(pb), len(gb)))
    for i in np.argsort(-pf, kind="stable"):
        if not len(gc):
            continue
        anyb[i] = M[i].max()
        same = gc == pc[i]
        if not same.any():
            continue
        best[i] = M[i][same].max()
        cand = np.where(same & ~used & (M[i] >= thr), M[i], -1.0)
        j = int(cand.argmax())
        if cand[j] >= thr:
            idx[i] = j
            used[j] = True
    return idx, best, anyb


def load():
    rows = defaultdict(list)
    for r in csv.DictReader(open(PREDS)):
        rows[r["image"]].append(r)
    recs = []
    imgs = sorted(p for p in (DATA / "images" / "val").iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
    for p in imgs:
        with Image.open(p) as im:
            w, h = im.size
        g = cv2.imread(str(p), cv2.IMREAD_REDUCED_GRAYSCALE_8)
        gc, gb = load_gt(DATA / "labels" / "val" / (p.stem + ".txt"), w, h)
        rr = rows.get(p.name, [])
        pc = np.array([int(r["cls"]) for r in rr], int)
        pb = np.array([[float(r[k]) for k in ("x1", "y1", "x2", "y2")] for r in rr], float).reshape(-1, 4)
        pf = np.array([float(r["conf"]) for r in rr], float)
        idx, best, anyb = match(pc, pb, pf, gc, gb)
        idx3, _, _ = match(pc, pb, pf, gc, gb, thr=.1)
        seq = sequence_of(p.name)
        recs.append(dict(name=p.name, seq=seq, place=place_of(seq), w=w, h=h, luma=float(g.mean()), gc=gc, gb=gb,
                         pc=pc, pb=pb, pf=pf, idx=idx, idx_loose=idx3, best=best, anyb=anyb))
    return recs


def ap_of(recs, c, mode="base"):
    conf, tp, n = [], [], 0
    for r in recs:
        m = r["pc"] == c
        n_gt = int((r["gc"] == c).sum())
        if mode == "oracle_loc":
            t = r["idx_loose"][m] >= 0; keep = np.ones(m.sum(), bool)
        else:
            t = r["idx"][m] >= 0; keep = np.ones(m.sum(), bool)
        if mode == "oracle_bg":
            keep = t | (r["anyb"][m] >= .1)
        if mode == "oracle_cls":
            keep = t | ~((r["anyb"][m] >= .5) & (r["best"][m] < .5))
        if mode == "oracle_miss":
            n_gt = len(set(r["idx"][m][r["idx"][m] >= 0].tolist()))
        conf += r["pf"][m][keep].tolist(); tp += t[keep].tolist(); n += n_gt
    return ap50(conf, tp, n), n


def ap_binned(recs, c, key, bins):
    """Per-box bins. A prediction matched to a GT of another bin is ignored; an unmatched one counts in its own bin."""
    out = {}
    for name, _, _ in bins:
        conf, tp, n = [], [], 0
        for r in recs:
            gin = np.array([key(b, r) == name for b in r["gb"]], bool) if len(r["gb"]) else np.zeros(0, bool)
            n += int(((r["gc"] == c) & gin).sum())
            for i in np.where(r["pc"] == c)[0]:
                j = r["idx"][i]
                if j >= 0:
                    if gin[j]:
                        conf.append(r["pf"][i]); tp.append(True)
                elif key(r["pb"][i], r) == name:
                    conf.append(r["pf"][i]); tp.append(False)
        v = ap50(conf, tp, n)
        out[name] = {"gt": n, "ap50": None if v is None else round(v, 3)}
    return out


def sweep(recs, c):
    conf = np.concatenate([r["pf"][r["pc"] == c] for r in recs])
    tp = np.concatenate([r["idx"][r["pc"] == c] >= 0 for r in recs])
    n = sum(int((r["gc"] == c).sum()) for r in recs)
    res = []
    for t in SWEEP:
        k = conf >= t
        T, F = int(tp[k].sum()), int((~tp[k]).sum())
        p = T / (T + F) if T + F else 0.0
        q = T / n
        res.append({"conf": float(t), "tp": T, "fp": F, "fn": n - T, "precision": round(p, 3), "recall": round(q, 3),
                    "f1": round(2 * p * q / (p + q), 3) if p + q else 0.0})
    return res, round(float(tp.sum()) / n, 3)


def boot(recs, c):
    by = defaultdict(list)
    for r in recs:
        by[r["seq"]].append(r)
    seqs, rng, vals = sorted(by), np.random.default_rng(SEED), []
    cache = {}
    for s in seqs:
        m = [(r["pf"][r["pc"] == c], r["idx"][r["pc"] == c] >= 0) for r in by[s]]
        cache[s] = (np.concatenate([a for a, _ in m]), np.concatenate([b for _, b in m]), sum(int((r["gc"] == c).sum()) for r in by[s]))
    for _ in range(N_BOOT):
        pick = rng.integers(0, len(seqs), len(seqs))
        cf = np.concatenate([cache[seqs[i]][0] for i in pick]); tp = np.concatenate([cache[seqs[i]][1] for i in pick])
        n = sum(cache[seqs[i]][2] for i in pick)
        if n:
            vals.append(ap50(cf, tp, n))
    return {"n_sequences": len(seqs), "resamples": len(vals), "p2.5": round(float(np.percentile(vals, 2.5)), 3),
            "p97.5": round(float(np.percentile(vals, 97.5)), 3)}


def geometry(split):
    """Normalised GT box statistics from YOLO label files (train/val only)."""
    if split not in ("train", "val"):
        raise SystemExit("REFUSED: train/val only")
    v = defaultdict(list)
    for f in (DATA / "labels" / split).glob("*.txt"):
        for ln in f.read_text().splitlines():
            a = ln.split()
            if len(a) >= 5:
                c, x, y, bw, bh = int(a[0]), *map(float, a[1:5])
                v[c].append((y, bh, bw, (bw * bh) ** .5, bw / max(bh, 1e-6)))
    out = {}
    for c, rows in v.items():
        A = np.array(rows)
        out[NAMES[c]] = {"boxes": len(A), **{f"{n}_p10_p50_p90": [round(float(q), 3) for q in np.percentile(A[:, i], [10, 50, 90])]
                                             for i, n in enumerate(("y_centre", "height", "width", "sqrt_area", "aspect_w_h"))}}
    return out


def main():
    if OUT.exists():
        sys.exit(f"refusing to overwrite {OUT}")
    t0 = time.time()
    recs = load()
    rep = {"status": "tested on saved VAL predictions; diagnostic AP, not an A1 result",
           "model": "runs/detect/card_C_11n_tgt_s0/weights/best.pt", "dataset": str(DATA), "split": "val", "preds": str(PREDS),
           "images": len(recs), "protocol": "greedy IoU 0.5, 101-point AP, conf>=0.001, NMS 0.7, imgsz 960"}
    size = lambda b, r: bin_name(((b[2] - b[0]) * (b[3] - b[1]) / (r["w"] * r["h"])) ** .5, SIZE_BINS)
    vpos = lambda b, r: bin_name(min((b[1] + b[3]) / 2 / r["h"], 8.99), VPOS_BINS)
    for c, cn in NAMES.items():
        d = {"ap50": round(ap_of(recs, c)[0], 3), "gt": ap_of(recs, c)[1],
             "oracle_ap50": {m: round(ap_of(recs, c, m)[0], 3) for m in ("oracle_bg", "oracle_loc", "oracle_cls", "oracle_miss")},
             "bootstrap_by_sequence_95": boot(recs, c), "by_size": ap_binned(recs, c, size, SIZE_BINS),
             "by_vertical_position": ap_binned(recs, c, vpos, VPOS_BINS), "by_luma": {}, "by_place": {}}
        for n, a, b in LUMA_BINS:
            sub = [r for r in recs if a <= r["luma"] < b]
            v = ap_of(sub, c) if sub else (None, 0)
            d["by_luma"][n] = {"images": len(sub), "gt": v[1], "ap50": None if v[0] is None else round(v[0], 3)}
        for pl in sorted({r["place"] for r in recs}):
            sub = [r for r in recs if r["place"] == pl]
            v = ap_of(sub, c)
            d["by_place"][pl] = {"images": len(sub), "gt": v[1], "ap50": None if v[0] is None else round(v[0], 3)}
        d["threshold_sweep"], d["recall_ceiling_conf0.001"] = sweep(recs, c)
        rep[cn] = d
    rep["gt_geometry"] = {s: geometry(s) for s in ("train", "val")}
    rep["seconds"] = round(time.time() - t0, 1)
    OUT.mkdir(parents=True)
    json.dump(rep, open(OUT / "error_analysis.json", "w"), indent=1)
    brief = {k: v for k, v in rep.items() if k not in NAMES.values()}
    for cn in NAMES.values():
        brief[cn] = {k: v for k, v in rep[cn].items() if k != "threshold_sweep"}
        s = rep[cn]["threshold_sweep"]
        brief[cn]["best_f1_on_val"] = max(s, key=lambda x: x["f1"])
        brief[cn]["at_conf_0.25"] = next(x for x in s if x["conf"] == .25)
    print(json.dumps(brief, indent=None, separators=(",", ":")))


if __name__ == "__main__":
    main()
