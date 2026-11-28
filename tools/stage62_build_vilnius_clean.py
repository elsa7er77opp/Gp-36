"""Stage 62: build a clean Vilnius candidate set from Ahmed's bump review. No training.

Input: review/stage62/vilnius_bump_review/review_items.csv + a decisions CSV exported from review.html.
Output: a NEW folder (default data/incoming_2026-11-23/vilnius_clean_958x960). Source data is read only.

Rules:
- Every box in review_items.csv must have a decision, unless --allow-partial is given for a dry test.
- An image is used only if all its speedbump boxes are "raised". One non-raised box drops the whole image,
  because keeping it would teach an unlabelled or wrong region.
- Classes follow CARD: 0 pothole, 1 speed_bump. Manhole boxes are removed.
- Images are letterboxed to CARD's 958x960 (aspect kept, no crop); boxes are remapped, clipped and validated.
- Roboflow splits are ignored. All output goes to images/train for a later proposal. No val or test is created.
"""
import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "review/stage62/vilnius_bump_review"
INCOMING = ROOT / "data/incoming_2026-11-23"
W, H = 958, 960
CAP = 12_000_000_000
PAD = (114, 114, 114)
MIN_SIDE = 2 / 960
VALID = {"raised", "flat", "synthetic", "unsure", "bad_box"}


def remap(box, sw, sh):
    """YOLO box in a source image -> YOLO box after letterboxing to WxH, or None if degenerate."""
    x, y, w, h = box
    s = min(W / sw, H / sh)
    nw, nh = sw * s, sh * s
    ox, oy = (W - round(nw)) // 2, (H - round(nh)) // 2
    x1 = max(0.0, (x - w / 2) * round(nw) + ox)
    y1 = max(0.0, (y - h / 2) * round(nh) + oy)
    x2 = min(float(W), (x + w / 2) * round(nw) + ox)
    y2 = min(float(H), (y + h / 2) * round(nh) + oy)
    bw, bh = (x2 - x1) / W, (y2 - y1) / H
    if bw < MIN_SIDE or bh < MIN_SIDE:
        return None
    return (x1 + x2) / 2 / W, (y1 + y2) / 2 / H, bw, bh


def letterbox(im):
    s = min(W / im.width, H / im.height)
    nw, nh = round(im.width * s), round(im.height * s)
    out = Image.new("RGB", (W, H), PAD)
    out.paste(im.resize((nw, nh), Image.Resampling.BILINEAR), ((W - nw) // 2, (H - nh) // 2))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("decisions")
    ap.add_argument("--out", default=str(INCOMING / "vilnius_clean_958x960"))
    ap.add_argument("--allow-partial", action="store_true", help="test only")
    a = ap.parse_args()
    out = Path(a.out)
    if out.exists():
        sys.exit(f"BLOCKED: {out} already exists. Nothing was overwritten.")
    with open(REVIEW / "review_items.csv", encoding="utf-8", newline="") as f:
        items = list(csv.DictReader(f))
    with open(a.decisions, encoding="utf-8-sig", newline="") as f:
        dec = {r["box_id"]: r["decision"] for r in csv.DictReader(f)}
    ids = {r["box_id"] for r in items}
    if set(dec) - ids or set(dec.values()) - VALID:
        sys.exit("BLOCKED: decisions contain unknown box ids or values.")
    missing = ids - set(dec)
    if missing and not a.allow_partial:
        sys.exit(f"BLOCKED: {len(missing)} of {len(ids)} boxes have no decision.")
    by_img = defaultdict(list)
    for r in items:
        by_img[r["image"]].append(dec.get(r["box_id"], "missing"))
    keep = sorted(k for k, v in by_img.items() if all(d == "raised" for d in v))
    if not keep:
        sys.exit("BLOCKED: no image has only raised boxes.")
    (out / "images/train").mkdir(parents=True)
    (out / "labels/train").mkdir(parents=True)
    boxes, dropped, bytes_out = Counter(), 0, 0
    base = sum(p.stat().st_size for p in INCOMING.rglob("*") if p.is_file())
    for rel in keep:
        src = ROOT / rel
        with Image.open(src) as im:
            im = im.convert("RGB")
            sw, sh = im.size
            lines = []
            for line in (src.parents[1] / "labels" / (src.stem + ".txt")).read_text(encoding="utf-8").splitlines():
                t = line.split()
                if len(t) != 5 or t[0] == "1":
                    continue
                b = remap(tuple(map(float, t[1:])), sw, sh)
                if b is None:
                    dropped += 1
                    continue
                c = {"0": 0, "2": 1}[t[0]]
                boxes[c] += 1
                lines.append(f"{c} " + " ".join(f"{v:.6f}" for v in b))
            target = out / "images/train" / (src.stem + ".jpg")
            letterbox(im).save(target, quality=92)
        bytes_out += target.stat().st_size
        if base + bytes_out > CAP:
            sys.exit(f"BLOCKED: output passed the 12 GB incoming cap. Partial folder kept: {out}")
        (out / "labels/train" / (src.stem + ".txt")).write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    (out / "data.yaml").write_text("# Candidate only. Not approved for training.\npath: .\ntrain: images/train\nnames:\n  0: pothole\n  1: speed_bump\n", encoding="utf-8")
    report = {"source": "Vilnius v4, CC BY 4.0", "size": [W, H], "images_reviewed": len(by_img), "images_kept": len(keep),
              "decisions": dict(Counter(dec.values())), "undecided": len(missing),
              "boxes": {"pothole": boxes[0], "speed_bump": boxes[1]}, "boxes_dropped_degenerate": dropped,
              "image_bytes": bytes_out, "training_approved": False}
    (out / "build_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
