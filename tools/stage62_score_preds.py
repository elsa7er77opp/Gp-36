"""Stage 62 - score a save_json predictions.json on CARD v4 VAL only (no inference, no training).

Needed because tools/metrics_report.py requires <data>/manifest.csv, which CARD v4 does not have.
Protocol: same as tools/stage62_error_analysis.py (greedy IoU 0.5, 101-point AP). category_id = class + 1.
Run: venv\\Scripts\\python.exe -B tools\\stage62_score_preds.py --pred <predictions.json> --out <new.json>
"""
import argparse, json, sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from error_analysis import NAMES, load_gt  # noqa: E402
from stage61_place_audit import ap50  # noqa: E402
from stage62_error_analysis import DATA, match  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if "test" in a.pred.lower():
        sys.exit("REFUSED: VAL only.")
    out = Path(a.out)
    if out.exists():
        sys.exit(f"refusing to overwrite {out}")
    by = defaultdict(list)
    for r in json.load(open(a.pred)):
        by[str(r["image_id"])].append(r)
    acc = {c: {"conf": [], "tp": [], "gt": 0} for c in NAMES}
    imgs = sorted(p for p in (DATA / "images" / "val").iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
    for p in imgs:
        with Image.open(p) as im:
            w, h = im.size
        gc, gb = load_gt(DATA / "labels" / "val" / (p.stem + ".txt"), w, h)
        rr = by.get(p.stem, [])
        pc = np.array([int(r["category_id"]) - 1 for r in rr], int)
        pb = np.array([[r["bbox"][0], r["bbox"][1], r["bbox"][0] + r["bbox"][2], r["bbox"][1] + r["bbox"][3]] for r in rr], float).reshape(-1, 4)
        pf = np.array([float(r["score"]) for r in rr], float)
        idx, _, _ = match(pc, pb, pf, gc, gb)
        for c in NAMES:
            m = pc == c
            acc[c]["conf"] += pf[m].tolist(); acc[c]["tp"] += (idx[m] >= 0).tolist(); acc[c]["gt"] += int((gc == c).sum())
    rep = {"pred": a.pred, "dataset": str(DATA), "split": "val", "images": len(imgs), "matched_image_ids": sum(p.stem in by for p in imgs),
           "protocol": "greedy IoU 0.5, 101-point AP; diagnostic, not an A1 result",
           **{NAMES[c]: {"gt": v["gt"], "predictions": len(v["conf"]), "ap50": round(ap50(v["conf"], v["tp"], v["gt"]), 3)} for c, v in acc.items()}}
    out.parent.mkdir(parents=True, exist_ok=True)
    json.dump(rep, open(out, "w"), indent=1)
    print(json.dumps(rep))


if __name__ == "__main__":
    main()
