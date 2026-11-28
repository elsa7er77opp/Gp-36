"""Stage 61 (P1.1) - read-only place audit of card_C_11n_tgt_s0 on CARD v4 VAL only.

CPU inference only (device=cpu, no GPU job). Refuses any path containing 'test'.
Never overwrites: if --out exists a timestamped sibling folder is used.

Outputs (in --out):
  preds_val.csv          every prediction (conf >= 0.001, NMS iou 0.7, max_det 300 = Ultralytics val defaults)
  ap_per_sequence.csv    AP50 per class per recording sequence
  ap_per_place.csv       AP50 per class per place (region + first word of the sequence name)
  fp_breakdown.csv       pothole/speed_bump FPs at conf >= 0.25 split by best IoU with a same-class GT
  sample50/              50 drawn images from the FP town (GT green, TP blue, FP red) + sample50.csv
  run_info.json          settings, weight hash, timing

AP50: greedy match by confidence at IoU >= 0.5 (COCO style), 101-point interpolated area
(the Ultralytics 'interp' method). Small differences from `yolo val` are expected
(Ultralytics uses a different matching routine and rectangular batches).
"""
import argparse, csv, hashlib, json, random, re, sys, time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from error_analysis import NAMES, iou, load_gt, sequence_of  # noqa: E402


def place_of(seq):
    region, _, name = seq.partition("__")
    m = re.match(r"[A-Za-z]+", name)
    return f"{region}__{(m.group(0) if m else name).lower()}"


def ap50(confs, tps, n_gt):
    """101-point interpolated AP. confs/tps: lists over predictions; n_gt: int."""
    if n_gt == 0:
        return None
    if len(confs) == 0:
        return 0.0
    order = np.argsort(-np.asarray(confs, float), kind="stable")
    tp = np.asarray(tps, float)[order]
    ctp, cfp = np.cumsum(tp), np.cumsum(1 - tp)
    rec = ctp / n_gt
    prec = ctp / (ctp + cfp)
    mrec = np.concatenate(([0.0], rec, [1.0]))
    mpre = np.concatenate(([1.0], prec, [0.0]))
    mpre = np.flip(np.maximum.accumulate(np.flip(mpre)))
    x = np.linspace(0, 1, 101)
    return float(np.trapezoid(np.interp(x, mrec, mpre), x))


def match(pc, pb, pconf, gc, gb, thr=0.5):
    """Greedy by confidence, same class. Returns tp flags and best same-class IoU per prediction."""
    tp = np.zeros(len(pc), bool)
    best = np.zeros(len(pc))
    used = np.zeros(len(gc), bool)
    M = iou(pb, gb) if len(pb) and len(gb) else np.zeros((len(pb), len(gb)))
    for i in np.argsort(-pconf, kind="stable"):
        same = gc == pc[i]
        if not same.any():
            continue
        row = np.where(same, M[i], -1.0)
        best[i] = row.max()
        cand = np.where(same & ~used & (M[i] >= thr), M[i], -1.0)
        j = int(cand.argmax())
        if cand[j] >= thr:
            tp[i] = True
            used[j] = True
    return tp, best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weights", default="runs/detect/card_C_11n_tgt_s0/weights/best.pt")
    ap.add_argument("--data", default="data/road_hazards_card_v4")
    ap.add_argument("--split", default="val")
    ap.add_argument("--imgsz", type=int, default=960)
    ap.add_argument("--fp_town", default="Italy__avetrana")
    ap.add_argument("--n_sample", type=int, default=50)
    ap.add_argument("--seed", type=int, default=61)
    ap.add_argument("--out", default="review/stage61/audit")
    ap.add_argument("--preds", default=None, help="reuse an existing preds_val.csv instead of inference")
    a = ap.parse_args()
    if a.split != "val" or "test" in a.data.lower() or "test" in a.split.lower():
        sys.exit("REFUSED: VAL only (owner rule).")
    out = Path(a.out)
    if out.exists():
        out = Path(f"{a.out}_{time.strftime('%Y%m%d-%H%M%S')}")
    out.mkdir(parents=True)
    img_dir = Path(a.data) / "images" / a.split
    lbl_dir = Path(a.data) / "labels" / a.split
    imgs = sorted(p for p in img_dir.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
    import cv2
    t0 = time.time()
    preds = {}  # name -> (cls, box, conf)
    if a.preds:
        rows = defaultdict(list)
        for r in csv.DictReader(open(a.preds)):
            rows[r["image"]].append(r)
        for p in imgs:
            rr = rows.get(p.name, [])
            preds[p.name] = (np.array([int(r["cls"]) for r in rr], int),
                             np.array([[float(r[k]) for k in ("x1", "y1", "x2", "y2")] for r in rr], float).reshape(-1, 4),
                             np.array([float(r["conf"]) for r in rr], float))
    else:
        from ultralytics import YOLO
        model = YOLO(a.weights)
        with open(out / "preds_val.csv", "w", newline="") as f:
            wr = csv.writer(f); wr.writerow(["image", "cls", "conf", "x1", "y1", "x2", "y2"])
            for k, p in enumerate(imgs):
                r = model.predict(str(p), imgsz=a.imgsz, conf=0.001, iou=0.7, max_det=300, device="cpu", verbose=False)[0]
                b = r.boxes
                c = b.cls.numpy().astype(int); bx = b.xyxy.numpy(); cf = b.conf.numpy()
                preds[p.name] = (c, bx, cf)
                for i in range(len(c)):
                    wr.writerow([p.name, c[i], f"{cf[i]:.5f}", *[f"{v:.1f}" for v in bx[i]]])
                if k % 200 == 0:
                    print(f"{k}/{len(imgs)} {time.time() - t0:.0f}s", flush=True)
    t_inf = time.time() - t0

    acc = {lvl: defaultdict(lambda: {c: {"conf": [], "tp": [], "gt": 0} for c in NAMES}) for lvl in ("seq", "place", "all")}
    fpb = defaultdict(lambda: defaultdict(int))
    per_img = {}
    for p in imgs:
        h, w = cv2.imread(str(p)).shape[:2]
        gc, gb = load_gt(lbl_dir / (p.stem + ".txt"), w, h)
        pc, pb, pf = preds[p.name]
        tp, best = match(pc, pb, pf, gc, gb)
        seq = sequence_of(p.name); plc = place_of(seq)
        for lvl, key in (("seq", seq), ("place", plc), ("all", "ALL")):
            d = acc[lvl][key]
            for c in NAMES:
                d[c]["gt"] += int((gc == c).sum())
                m = pc == c
                d[c]["conf"] += pf[m].tolist(); d[c]["tp"] += tp[m].tolist()
        hi = pf >= 0.25
        for i in np.where(hi & ~tp)[0]:
            b = best[i]
            bucket = "iou_0" if b <= 0 else ("iou_0-0.1" if b < 0.1 else ("iou_0.1-0.3" if b < 0.3 else "iou_0.3-0.5"))
            fpb[(plc, NAMES[pc[i]])][bucket] += 1
        per_img[p.name] = dict(seq=seq, place=plc, w=w, h=h, gc=gc, gb=gb, pc=pc, pb=pb, pf=pf, tp=tp,
                               n_fp=int((hi & ~tp).sum()), n_fp_pothole=int((hi & ~tp & (pc == 0)).sum()))

    def dump(lvl, fname, nimg):
        with open(out / fname, "w", newline="") as f:
            wr = csv.writer(f)
            wr.writerow(["group", "images", "pothole_gt", "pothole_ap50", "speed_bump_gt", "speed_bump_ap50"])
            for key in sorted(acc[lvl]):
                d = acc[lvl][key]
                row = [key, nimg[key]]
                for c in NAMES:
                    v = ap50(d[c]["conf"], d[c]["tp"], d[c]["gt"])
                    row += [d[c]["gt"], "n/a (no GT)" if v is None else f"{v:.3f}"]
                wr.writerow(row)

    nseq = defaultdict(int); nplc = defaultdict(int)
    for v in per_img.values():
        nseq[v["seq"]] += 1; nplc[v["place"]] += 1
    dump("seq", "ap_per_sequence.csv", nseq)
    dump("place", "ap_per_place.csv", nplc)
    dump("all", "ap_all.csv", {"ALL": len(per_img)})
    with open(out / "fp_breakdown.csv", "w", newline="") as f:
        wr = csv.writer(f)
        cols = ["iou_0", "iou_0-0.1", "iou_0.1-0.3", "iou_0.3-0.5"]
        wr.writerow(["place", "class", *cols, "total"])
        for (plc, cn), d in sorted(fpb.items()):
            wr.writerow([plc, cn, *[d[k] for k in cols], sum(d.values())])

    # 50-image sample from the FP town: images with >=1 pothole FP at conf>=0.25, seeded
    pool = sorted(n for n, v in per_img.items() if v["place"] == a.fp_town and v["n_fp_pothole"] > 0)
    rng = random.Random(a.seed)
    pick = sorted(rng.sample(pool, min(a.n_sample, len(pool))))
    sd = out / "sample50"; sd.mkdir()
    with open(sd / "sample50.csv", "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["file", "image", "sequence", "gt_pothole", "gt_speed_bump", "tp", "fp_pothole", "fp_all",
                     "ahmed_verdict (unlabelled_pothole / patch_or_crack / box_too_small_or_big / shadow_or_other / label_ok_model_wrong)", "notes"])
        for k, n in enumerate(pick):
            v = per_img[n]
            im = cv2.imread(str(img_dir / n))
            for c, b in zip(v["gc"], v["gb"]):
                cv2.rectangle(im, tuple(map(int, b[:2])), tuple(map(int, b[2:])), (0, 200, 0), 3)
                cv2.putText(im, f"GT {NAMES[c]}", (int(b[0]), int(b[1]) - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 0), 2)
            for c, b, cf, t in zip(v["pc"], v["pb"], v["pf"], v["tp"]):
                if cf < 0.25:
                    continue
                col = (255, 120, 0) if t else (0, 0, 255)
                cv2.rectangle(im, tuple(map(int, b[:2])), tuple(map(int, b[2:])), col, 2)
                cv2.putText(im, f"{'TP' if t else 'FP'} {NAMES[c][:4]} {cf:.2f}", (int(b[0]), int(b[3]) + 18),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, col, 2)
            fn = f"{k:02d}_{n}"
            cv2.imwrite(str(sd / fn), im)
            hi = v["pf"] >= 0.25
            wr.writerow([fn, n, v["seq"], int((v["gc"] == 0).sum()), int((v["gc"] == 1).sum()),
                         int((hi & v["tp"]).sum()), v["n_fp_pothole"], v["n_fp"], "", ""])

    sha = hashlib.sha256(Path(a.weights).read_bytes()).hexdigest()[:12]
    json.dump(dict(weights=a.weights, weights_sha256_12=sha, data=a.data, split=a.split, images=len(imgs), imgsz=a.imgsz,
                   predict=dict(conf=0.001, iou_nms=0.7, max_det=300, device="cpu"), match_iou=0.5, fp_conf=0.25,
                   preds_reused=a.preds, fp_town=a.fp_town, sample_pool=len(pool), sample_n=len(pick), seed=a.seed,
                   inference_seconds=round(t_inf, 1), total_seconds=round(time.time() - t0, 1)),
              open(out / "run_info.json", "w"), indent=2)
    print("written to", out)


if __name__ == "__main__":
    main()
