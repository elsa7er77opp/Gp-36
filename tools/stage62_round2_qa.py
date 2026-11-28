"""Stage 62: read-only QA of the two round 2 downloads. CPU only, no model, no training.

Outputs go to review/stage62/round2_qa/<name>/:
  label_qa.json      format, class counts, box sizes, corrupt images, duplicates, near-duplicate groups
  sheet_<class>.jpg  36 random images (seed 0) with that class drawn, for visual review
  leak_card_v4.csv   hash and family check against CARD v4
  leak_protected.csv hash and family check against the protected eval hashes

Run: venv\\Scripts\\python.exe -I tools\\stage62_round2_qa.py
"""
import hashlib
import json
import random
import re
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
from gp36data.hashing import dhash  # noqa: E402

IN = ROOT / "data/incoming_2026-11-23"
OUT = ROOT / "review/stage62/round2_qa"
CARD_H = ROOT / "review/stage62/vilnius_qa/card_v4_hashes.npz"
PROT_H = ROOT / "review/old/new_data_r3/protected_hashes.npz"
SETS = {"speedbump_v15": (IN / "rf_speedbump_v15/extracted", ["Rumble Strip", "Speed-Bump"]),
        "hrp4k": (IN / "hrp4k/extracted/HRP4K", ["pothole"])}
SPLITS = ["train", "valid", "test"]
EXT = {".jpg", ".jpeg", ".png"}
COLORS = ["red", "yellow", "cyan"]


def class_names(name, src):
    if name != "speedbump_v15":
        return SETS[name][1]
    text = (src / "data.yaml").read_text(encoding="utf-8", errors="replace")
    m = re.search(r"names:\s*\[(.*?)\]", text, re.S)
    if m:
        return [x.strip().strip("'\"") for x in m.group(1).split(",")]
    return SETS[name][1]


def read_label(p, n):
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
        if not 0 <= c < n:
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
        return size, d, hashlib.sha256(f.read_bytes()).hexdigest()
    except Exception as e:  # corrupt images are a QA result
        return None, None, type(e).__name__


def near_groups(h, split):
    parent = list(range(len(h)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    total = cross = 0
    for i in range(len(h) - 1):
        hit = np.nonzero(np.bitwise_count(np.bitwise_xor(h[i + 1:], h[i])) <= 4)[0]
        total += len(hit)
        cross += int((split[i + 1:][hit] != split[i]).sum())
        for j in hit:
            parent[find(i)] = find(i + 1 + int(j))
    sizes = Counter(find(i) for i in range(len(h)))
    return {"pairs": total, "pairs_crossing_source_splits": cross, "groups": len(sizes),
            "largest_group": max(sizes.values(), default=0), "images_in_groups_of_2_plus": sum(v for v in sizes.values() if v > 1)}


def family(stem):
    return re.sub(r"\d+", "#", stem.split("_jpg.rf.")[0].split(".rf.")[0])[:32]


def qa(name, src):
    names = class_names(name, src)
    report, items = {"class_names": names}, []
    for s in SPLITS:
        imgs = sorted(p for p in (src / s / "images").iterdir() if p.suffix.lower() in EXT)
        labels = {p.stem: p for p in (src / s / "labels").glob("*.txt")}
        cls, bad, area = Counter(), Counter(), {n: [] for n in names}
        empty = missing = 0
        for f in imgs:
            lb = labels.get(f.stem)
            if lb is None:
                missing += 1
                continue
            boxes, b = read_label(lb, len(names))
            bad.update(b)
            empty += not boxes
            for c, _, _, w, h in boxes:
                cls[names[c]] += 1
                area[names[c]].append((w * h) ** 0.5)
            items.append((s, f, boxes))
        orphan = sorted(set(labels) - {f.stem for f in imgs})
        orphan_boxes = sum(len(read_label(labels[k], len(names))[0]) for k in orphan)
        report[s] = {"images": len(imgs), "label_files": len(labels), "images_missing_label": missing,
                     "labels_without_image": len(orphan), "boxes_in_labels_without_image": orphan_boxes,
                     "hazard_free_images": empty, "boxes": {n: cls[n] for n in names}, "problems": dict(bad),
                     "median_sqrt_area": {n: round(statistics.median(v), 4) if v else None for n, v in area.items()}}
    with ThreadPoolExecutor(6) as ex:
        info = list(ex.map(image_info, [f for _, f, _ in items]))
    report["corrupt_images"] = [str(it[1].relative_to(src)) for i, it in zip(info, items) if i[0] is None]
    report["image_sizes_top5"] = [[f"{k[0]}x{k[1]}", v] for k, v in Counter(i[0] for i in info if i[0]).most_common(5)]
    ok = [(i, it[0]) for i, it in zip(info, items) if i[0]]
    report["exact_duplicate_images"] = len(ok) - len({x[0][2] for x in ok})
    h = np.array([x[0][1] for x in ok], dtype=np.uint64)
    report["near_duplicates_dhash_le4"] = near_groups(h, np.array([x[1] for x in ok]))
    report["filename_families_top15"] = Counter(family(it[1].stem) for it in items).most_common(15)
    return report, items, names


def sheets(items, names, out):
    rng = random.Random(0)
    for c, n in enumerate(names):
        pool = [(f, b) for _, f, b in items if any(x[0] == c for x in b)]
        pick = rng.sample(pool, min(36, len(pool)))
        sheet = Image.new("RGB", (6 * 260, 6 * 200), "black")
        for k, (f, boxes) in enumerate(pick):
            with Image.open(f) as im:
                im.draft("RGB", (512, 512))
                t = im.convert("RGB").resize((256, 196))
            dr = ImageDraw.Draw(t)
            for b in boxes:
                x, y, w, h = b[1] * 256, b[2] * 196, b[3] * 256, b[4] * 196
                dr.rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], outline=COLORS[b[0]], width=2)
            sheet.paste(t, (k % 6 * 260 + 2, k // 6 * 200 + 2))
        sheet.save(out / f"sheet_{re.sub(r'[^a-z0-9]+', '_', n.lower())}.jpg", quality=85)


def main():
    tool = str(ROOT / "tools/leak_check.py")
    for name, (src, _) in SETS.items():
        out = OUT / name
        out.mkdir(parents=True, exist_ok=True)
        report, items, names = qa(name, src)
        (out / "label_qa.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
        print(name, "label QA done", flush=True)
        sheets(items, names, out)
        print(name, "sheets done", flush=True)
        for csv_name, hashes in (("leak_card_v4.csv", CARD_H), ("leak_protected.csv", PROT_H)):
            subprocess.run([sys.executable, "-I", tool, str(src), str(out / csv_name), "--hashes", str(hashes)], check=True)
        print(name, "leak checks done", flush=True)
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
