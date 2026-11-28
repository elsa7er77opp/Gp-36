"""make_val_clip.py - build a video from CARD VALIDATION images (every N-th frame, sorted by name = by sequence),
so detect_stream.py can measure camera-to-decision latency on real road images. VAL ONLY. The clip stays on this laptop."""
import argparse
from pathlib import Path

import cv2

ap = argparse.ArgumentParser()
ap.add_argument("--data", default="data/road_hazards_card_v4")
ap.add_argument("--out", default="runs/demo/val_clip.mp4")
ap.add_argument("--every", type=int, default=7)
ap.add_argument("--fps", type=float, default=10.0)
a = ap.parse_args()
imgs = sorted((Path(a.data) / "images" / "val").glob("*.jpg"))[::a.every]
out = Path(a.out)
if out.exists():
    raise SystemExit(f"{out} already exists - not overwritten")
out.parent.mkdir(parents=True, exist_ok=True)
first = cv2.imread(str(imgs[0])); h, w = first.shape[:2]
vw = cv2.VideoWriter(str(out), cv2.VideoWriter_fourcc(*"mp4v"), a.fps, (w, h))
n = 0
for p in imgs:
    im = cv2.imread(str(p))
    if im is None:
        continue
    if im.shape[:2] != (h, w):
        im = cv2.resize(im, (w, h))
    vw.write(im); n += 1
vw.release()
print(f"wrote {n} frames ({w}x{h}) to {out}")
