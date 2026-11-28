"""Stage 62: read-only QA of the Vilnius v4 export. CPU only, no model, no training.

Outputs go to review/stage62/vilnius_qa/:
  label_qa.json          label format, class counts, box sizes, corrupt images, internal duplicates
  sheet_<class>.jpg      36 random train images (seed 0) with that class drawn, for human review
  card_v4_hashes.npz     dHash/pHash/SHA-256 of CARD v4 images. Hashes only: no labels, no model
  leak_card_v4.csv       Vilnius vs CARD v4 train/val/test
  leak_protected.csv     Vilnius vs review/new_data_r3/protected_hashes.npz

Run: venv\\Scripts\\python.exe -I tools\\stage62_vilnius_qa.py
"""
import hashlib
import json
import random
import statistics
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from gp36data.hashing import dhash, phash  # noqa: E402

SRC = ROOT / "data/incoming_2026-11-23/rf_vilnius_full/extracted"
CARD = ROOT / "data/road_hazards_card_v4/images"
OUT = ROOT / "review/stage62/vilnius_qa"
NAMES = ["pothole", "manhole", "speedbump"]
COLORS = ["red", "cyan", "yellow"]
EXT = {".jpg", ".jpeg", ".png"}
SPLITS = ["train", "valid", "test"]


def images(d):
    return sorted(p for p in Path(d).iterdir() if p.suffix.lower() in EXT)


def read_label(p):
    """-> (boxes, problems). Boxes are (class, x, y, w, h)."""
    boxes, bad = [], Counter()
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        t = line.split()
        if not t:
            continue
        if len(t) != 5:
            bad["polygon_or_wrong_columns"] += 1
            continue
        try:
            c, x, y, w, h = int(t[0]), *map(float, t[1:])
        except ValueError:
            bad["not_numeric"] += 1
            continue
        if c not in (0, 1, 2):
            bad["bad_class"] += 1
            continue
        if w <= 0 or h <= 0:
            bad["zero_size"] += 1
            continue
        if x - w / 2 < -0.001 or y - h / 2 < -0.001 or x + w / 2 > 1.001 or y + h / 2 > 1.001:
            bad["outside_image"] += 1
        boxes.append((c, x, y, w, h))
    return boxes, bad


def image_info(f):
    try:
        with Image.open(f) as im:
            size = im.size
            im.draft("RGB", (512, 512))
            d = int(dhash(im.convert("RGB")))
        return f, size, d, hashlib.sha256(f.read_bytes()).hexdigest()
    except Exception as e:  # corrupt images are a QA result
        return f, None, None, type(e).__name__


def near_pairs(h, split):
    """Pairs of images with dHash distance <= 4: total and crossing Roboflow splits."""
    total, cross = 0, 0
    for i in range(len(h) - 1):
        hit = np.nonzero(np.bitwise_count(np.bitwise_xor(h[i + 1:], h[i])) <= 4)[0]
        total += len(hit)
        cross += int((split[i + 1:][hit] != split[i]).sum())
    return total, cross


def label_qa():
    report, items = {}, []
    expected = {SRC / n for n in ("data.yaml", "README.dataset.txt", "README.roboflow.txt")}
    for s in SPLITS:
        imgs = images(SRC / s / "images")
        expected |= set(imgs)
        cls, bad, area = Counter(), Counter(), {n: [] for n in NAMES}
        empty = missing = 0
        for f in imgs:
            lb = SRC / s / "labels" / (f.stem + ".txt")
            expected.add(lb)
            if not lb.exists():
                missing += 1
                continue
            boxes, b = read_label(lb)
            bad.update(b)
            empty += not boxes
            for c, _, _, w, h in boxes:
                cls[NAMES[c]] += 1
                area[NAMES[c]].append((w * h) ** 0.5)
            items.append((s, f, boxes))
        report[s] = {"images": len(imgs), "missing_labels": missing, "empty_labels": empty,
                     "boxes": {n: cls[n] for n in NAMES}, "problems": dict(bad),
                     "median_sqrt_area": {n: round(statistics.median(v), 4) if v else None for n, v in area.items()}}
    report["unexpected_files"] = sorted(str(p.relative_to(SRC)) for p in SRC.rglob("*") if p.is_file() and p not in expected)

    with ThreadPoolExecutor(6) as ex:
        info = list(ex.map(image_info, [f for _, f, _ in items]))
    report["corrupt_images"] = [str(f.relative_to(SRC)) for f, size, _, _ in info if size is None]
    report["image_sizes_top5"] = [[f"{k[0]}x{k[1]}", v] for k, v in Counter(i[1] for i in info if i[1]).most_common(5)]
    ok = [(i[2], i[3], it[0]) for i, it in zip(info, items) if i[1]]
    report["exact_duplicate_images"] = len(ok) - len({x[1] for x in ok})
    h = np.array([x[0] for x in ok], dtype=np.uint64)
    split = np.array([x[2] for x in ok])
    total, cross = near_pairs(h, split)
    report["near_duplicate_pairs_dhash_le4"] = {"total": total, "crossing_roboflow_splits": cross}
    (OUT / "label_qa.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("label QA done", flush=True)
    return items


def sheets(items):
    rng = random.Random(0)
    for c, name in enumerate(NAMES):
        pool = [(f, b) for s, f, b in items if s == "train" and any(x[0] == c for x in b)]
        pick = rng.sample(pool, min(36, len(pool)))
        sheet = Image.new("RGB", (6 * 260, 6 * 200), "black")
        for k, (f, boxes) in enumerate(pick):
            with Image.open(f) as im:
                t = im.convert("RGB").resize((256, 196))
            dr = ImageDraw.Draw(t)
            for b in boxes:
                x, y, w, h = b[1] * 256, b[2] * 196, b[3] * 256, b[4] * 196
                dr.rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], outline=COLORS[b[0]], width=2)
            sheet.paste(t, (k % 6 * 260 + 2, k // 6 * 200 + 2))
        sheet.save(OUT / f"sheet_{name}.jpg", quality=85)
    print("contact sheets done", flush=True)


def card_hash(a):
    split, f = a
    with Image.open(f) as im:
        im.draft("RGB", (512, 512))
        im = im.convert("RGB")
        d, p = int(dhash(im)), int(phash(im))
    prefix = "train:" if split == "train" else f"card_{split}:"
    return d, p, prefix + f.name, hashlib.sha256(f.read_bytes()).hexdigest()


def build_card_hashes():
    path = OUT / "card_v4_hashes.npz"
    if path.exists():
        return path
    jobs = [(s, f) for s in ("train", "val", "test") for f in images(CARD / s)]
    with ThreadPoolExecutor(6) as ex:
        r = list(ex.map(card_hash, jobs))
    np.savez_compressed(path, dhash=np.array([x[0] for x in r], dtype=np.uint64),
                        phash=np.array([x[1] for x in r], dtype=np.uint64),
                        id=np.array([x[2] for x in r]), sha256=np.array([x[3] for x in r]))
    print(f"CARD v4 hashes: {len(r)}", flush=True)
    return path


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = label_qa()
    sheets(items)
    card = build_card_hashes()
    tool = str(ROOT / "tools/leak_check.py")
    for out, h in (("leak_card_v4.csv", card), ("leak_protected.csv", ROOT / "review/new_data_r3/protected_hashes.npz")):
        subprocess.run([sys.executable, "-I", tool, str(SRC), str(OUT / out), "--hashes", str(h)], check=True)
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
