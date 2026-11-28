"""error_analysis.py - where does a hazard model fail on the CARD validation set? (READ-ONLY on data; VAL ONLY)

For every val image: predict (conf >= --conf), match predictions to ground truth per class (IoU >= 0.5, greedy by
confidence), then count TP / FP / FN per class and per sequence. A prediction that overlaps a ground-truth box of the
OTHER class is counted as a class confusion. Writes a NEW folder (never overwrites):
  summary.json        per-class TP/FP/FN, precision, recall, confusions, settings, weight hash
  per_sequence.csv    the same counts per recording sequence (e.g. Italy__avetrana_1, Germany-Batch2__bibi_night_7)
  per_image.csv       counts per image
  examples/*.jpg      the 16 worst images (green = ground truth, red = false positive, yellow = matched, blue = missed)
Images and examples stay on this laptop.
"""
import argparse, csv, hashlib, json, time
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO

NAMES = {0: "pothole", 1: "speed_bump"}


def iou(a, b):
    """a: (n,4), b: (m,4) xyxy -> (n,m)"""
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)))
    x1 = np.maximum(a[:, None, 0], b[None, :, 0]); y1 = np.maximum(a[:, None, 1], b[None, :, 1])
    x2 = np.minimum(a[:, None, 2], b[None, :, 2]); y2 = np.minimum(a[:, None, 3], b[None, :, 3])
    inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    aa = (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1]); bb = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    return inter / (aa[:, None] + bb[None, :] - inter + 1e-9)


def load_gt(lbl, w, h):
    cls, box = [], []
    if lbl.exists():
        for line in lbl.read_text().split("\n"):
            p = line.split()
            if len(p) >= 5:
                c, x, y, bw, bh = int(p[0]), *map(float, p[1:5])
                cls.append(c); box.append([(x - bw / 2) * w, (y - bh / 2) * h, (x + bw / 2) * w, (y + bh / 2) * h])
    return np.array(cls, int), np.array(box, float).reshape(-1, 4)


def sequence_of(name):
    return "__".join(name.split("__")[:2])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weights", required=True)
    ap.add_argument("--data", default="data/road_hazards_card_v4")
    ap.add_argument("--imgsz", type=int, default=960)
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--iou", type=float, default=0.5)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    if out.exists():
        out = Path(f"{a.out}_{time.strftime('%Y%m%d-%H%M%S')}")
    (out / "examples").mkdir(parents=True)
    imgs = sorted((Path(a.data) / "images" / "val").glob("*.jpg"))
    assert imgs, "no val images found"
    model = YOLO(a.weights)
    tot = {c: defaultdict(int) for c in NAMES}
    seq = defaultdict(lambda: defaultdict(int))
    rows, keep = [], []
    t0 = time.time()
    for i in range(0, len(imgs), 16):
        batch = imgs[i:i + 16]
        for path, r in zip(batch, model.predict([str(p) for p in batch], imgsz=a.imgsz, conf=a.conf, verbose=False)):
            h, w = r.orig_shape
            gc, gb = load_gt(Path(a.data) / "labels" / "val" / (path.stem + ".txt"), w, h)
            pb = r.boxes.xyxy.cpu().numpy(); pc = r.boxes.cls.cpu().numpy().astype(int); ps = r.boxes.conf.cpu().numpy()
            gt_hit = np.zeros(len(gc), bool); kind = []
            for j in np.argsort(-ps):
                same = (gc == pc[j]) & ~gt_hit
                ov = iou(pb[j:j + 1], gb)[0] if len(gb) else np.array([])
                if same.any() and ov[same].max() >= a.iou:
                    k = np.where(same)[0][np.argmax(ov[same])]; gt_hit[k] = True; kind.append((j, "tp"))
                elif len(gb) and (gc != pc[j]).any() and ov[gc != pc[j]].max() >= a.iou:
                    kind.append((j, "confused"))
                else:
                    kind.append((j, "fp"))
            s = sequence_of(path.name); rec = {"image": path.name, "sequence": s}
            for c in NAMES:
                tp = sum(1 for j, k in kind if k == "tp" and pc[j] == c)
                fp = sum(1 for j, k in kind if k == "fp" and pc[j] == c)
                cf = sum(1 for j, k in kind if k == "confused" and pc[j] == c)
                fn = int(((gc == c) & ~gt_hit).sum())
                for key, v in (("tp", tp), ("fp", fp), ("confused_as", cf), ("fn", fn), ("gt", int((gc == c).sum()))):
                    tot[c][key] += v; seq[s][f"{NAMES[c]}_{key}"] += v; rec[f"{NAMES[c]}_{key}"] = v
            seq[s]["images"] += 1
            rows.append(rec)
            err = sum(rec[f"{n}_fp"] + rec[f"{n}_fn"] + rec[f"{n}_confused_as"] for n in NAMES.values())
            keep.append((err, path, gc, gb, gt_hit, pb, pc, ps, kind))
            keep = sorted(keep, key=lambda t: -t[0])[:16]
        print(f"{min(i + 16, len(imgs))}/{len(imgs)} images", flush=True)
    for n, (err, path, gc, gb, gt_hit, pb, pc, ps, kind) in enumerate(keep):
        im = cv2.imread(str(path))
        for k, b in enumerate(gb.astype(int)):
            cv2.rectangle(im, tuple(b[:2]), tuple(b[2:]), (0, 200, 0) if gt_hit[k] else (255, 120, 0), 3)
            cv2.putText(im, f"GT {NAMES[gc[k]]}", (b[0], max(b[1] - 6, 12)), 0, 0.6, (0, 200, 0), 2)
        for j, k in kind:
            b = pb[j].astype(int); col = {"tp": (0, 220, 255), "fp": (0, 0, 255), "confused": (255, 0, 255)}[k]
            cv2.rectangle(im, tuple(b[:2]), tuple(b[2:]), col, 2)
            cv2.putText(im, f"{k} {NAMES[pc[j]]} {ps[j]:.2f}", (b[0], b[3] + 18), 0, 0.6, col, 2)
        cv2.imwrite(str(out / "examples" / f"{n:02d}_err{err}_{path.name}"), im)
    summ = {"weights": a.weights, "weights_sha256_12": hashlib.sha256(Path(a.weights).read_bytes()).hexdigest()[:12],
            "data": a.data, "split": "val", "images": len(imgs), "imgsz": a.imgsz, "conf": a.conf, "iou_match": a.iou,
            "seconds": round(time.time() - t0, 1), "per_class": {}}
    for c, d in tot.items():
        tp, fp, fn, cf = d["tp"], d["fp"], d["fn"], d["confused_as"]
        summ["per_class"][NAMES[c]] = {**d, "precision": round(tp / max(tp + fp + cf, 1), 3), "recall": round(tp / max(tp + fn, 1), 3)}
    json.dump(summ, open(out / "summary.json", "w"), indent=2)
    keys = ["sequence", "images"] + [f"{n}_{k}" for n in NAMES.values() for k in ("gt", "tp", "fp", "confused_as", "fn")]
    with open(out / "per_sequence.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=keys); wr.writeheader()
        for s, d in sorted(seq.items(), key=lambda kv: -(kv[1]["pothole_fn"] + kv[1]["speed_bump_fn"] + kv[1]["pothole_fp"] + kv[1]["speed_bump_fp"])):
            wr.writerow({"sequence": s, **{k: d.get(k, 0) for k in keys[1:]}})
    with open(out / "per_image.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys())); wr.writeheader(); wr.writerows(rows)
    print(json.dumps(summ["per_class"], indent=2)); print("written to", out)


if __name__ == "__main__":
    main()
