"""Stage 62 (E2) - build a NEW hazard-free training folder from CARD v4 TRAIN frames only.

No existing file is changed. Reads data/road_hazards_card_v4/{images,labels}/train; never opens val or test.
Each output image is a crop that does not touch any labelled box (5% margin). Labels are empty files.
Output: data/incoming_2026-11-23/card_train_bg_crops/ + data.yaml + build_report.json + qa_contact.jpg
Risk: a crop can still contain a hazard that was never labelled, so review the QA sheet.
Run: venv\\Scripts\\python.exe -B tools\\stage62_build_bg_crops.py
"""
import json, random, re, sys
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "road_hazards_card_v4"
OUT = ROOT / "data" / "incoming_2026-11-23" / "card_train_bg_crops"
TARGET, SEED, CROP, MARGIN, TRIES = 1200, 62, 0.5, 0.05, 40
TRAIN_PLACES = {"augsburg", "germany", "ludwig", "munich", "nardo"}  # review/card_v1/place_split_report.json


def place(name):
    ds, seq, _ = name[:-4].split("__")
    return "germany" if ds == "Germany-Batch1" else re.match(r"[a-z]+", seq.lower()).group()


def boxes(path):
    out = []
    for ln in path.read_text().splitlines():
        a = ln.split()
        if len(a) >= 5:
            x, y, w, h = map(float, a[1:5])
            out.append((x - w / 2 - MARGIN, y - h / 2 - MARGIN, x + w / 2 + MARGIN, y + h / 2 + MARGIN))
    return out


def find_crop(bs, rng):
    for _ in range(TRIES):
        x0, y0 = rng.uniform(0, 1 - CROP), rng.uniform(0.25, 1 - CROP)
        x1, y1 = x0 + CROP, y0 + CROP
        if all(x1 <= b[0] or b[2] <= x0 or y1 <= b[1] or b[3] <= y0 for b in bs):
            return x0, y0, x1, y1
    return None


def main():
    if OUT.exists():
        sys.exit(f"refusing to overwrite {OUT}")
    names = sorted(p.name for p in (SRC / "images" / "train").glob("*.jpg"))
    bad = sorted({place(n) for n in names} - TRAIN_PLACES)
    if bad:
        sys.exit(f"STOP: train contains places outside the recorded train list: {bad}")
    by = defaultdict(list)
    for n in names:
        by[n.split("__")[1]].append(n)
    rng = random.Random(SEED)
    seqs = sorted(by)
    for s in seqs:
        rng.shuffle(by[s])
    (OUT / "images" / "train").mkdir(parents=True)
    (OUT / "labels" / "train").mkdir(parents=True)
    made, tried, per_seq, tiles = 0, 0, defaultdict(int), []
    while made < TARGET and any(by[s] for s in seqs):
        for s in seqs:
            if made >= TARGET or not by[s]:
                continue
            n = by[s].pop()
            tried += 1
            c = find_crop(boxes(SRC / "labels" / "train" / (n[:-4] + ".txt")), rng)
            if c is None:
                continue
            im = cv2.imread(str(SRC / "images" / "train" / n))
            h, w = im.shape[:2]
            crop = im[int(c[1] * h):int(c[3] * h), int(c[0] * w):int(c[2] * w)]
            stem = "bg62__" + n[:-4]
            cv2.imwrite(str(OUT / "images" / "train" / (stem + ".jpg")), crop, [cv2.IMWRITE_JPEG_QUALITY, 95])
            (OUT / "labels" / "train" / (stem + ".txt")).write_text("")
            made += 1
            per_seq[s] += 1
            if len(tiles) < 60 and made % max(1, TARGET // 60) == 0:
                tiles.append(cv2.resize(crop, (213, 160)))
    while len(tiles) % 10:
        tiles.append(np.zeros((160, 213, 3), np.uint8))
    cv2.imwrite(str(OUT / "qa_contact.jpg"), np.vstack([np.hstack(tiles[k:k + 10]) for k in range(0, len(tiles), 10)]), [cv2.IMWRITE_JPEG_QUALITY, 85])
    (OUT / "data.yaml").write_text(
        "# Stage 62 E2. Existing card_add training data + new hazard-free crops from CARD v4 TRAIN. Val unchanged.\n"
        f"path: {OUT.as_posix()}\n"
        "train:\n  - images/train\n  - ../../road_hazards_card_add/images/train\n  - ../../road_hazards_card_v4/images/train\n"
        "val: ../../road_hazards_card_v4/images/val\nnames:\n  0: pothole\n  1: speed_bump\n")
    size = sum(p.stat().st_size for p in (OUT / "images" / "train").iterdir())
    rep = {"status": "built, not used for training yet", "source": "CARD v4 images/train only", "made": made, "frames_tried": tried,
           "sequences_used": len(per_seq), "max_per_sequence": max(per_seq.values()), "min_per_sequence": min(per_seq.values()),
           "bytes": size, "crop_fraction": CROP, "box_margin": MARGIN, "seed": SEED}
    json.dump(rep, open(OUT / "build_report.json", "w"), indent=1)
    print(json.dumps(rep))


if __name__ == "__main__":
    main()
