"""Stage 62: list which Vilnius v4 images survive the leak rules. Read-only: copies and changes no data.

An image is excluded when it is a hash hit on CARD v4 or the protected sets, belongs to the GoPro family
(G + digits file name, or 3680x2760), or is connected to such an image by a chain of dHash distance <= 4
(same sequence risk). Output: review/stage62/vilnius_qa/filter_manifest.csv and filter_summary.json.
Label meaning is NOT checked here (painted markings and synthetic frames still need review).
"""
import csv
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from gp36data.hashing import dhash  # noqa: E402

QA = ROOT / "review/stage62/vilnius_qa"
NAMES = {"0": "pothole", "1": "manhole", "2": "speedbump"}


def read_csv(name):
    with open(QA / name, encoding="utf-8", newline="") as f:
        return {str(Path(r["image"]).resolve()): r for r in csv.DictReader(f)}


def info(p):
    with Image.open(p) as im:
        size = im.size
        im.draft("RGB", (512, 512))
        return size, int(dhash(im.convert("RGB")))


def find(par, a):
    while par[a] != a:
        par[a] = par[par[a]]
        a = par[a]
    return a


def main():
    card, prot = read_csv("leak_card_v4.csv"), read_csv("leak_protected.csv")
    paths = sorted(card)
    if set(paths) != set(prot):
        sys.exit("BLOCKED: the two leak reports list different images.")
    with ThreadPoolExecutor(6) as ex:
        meta = list(ex.map(info, paths))
    h = np.array([m[1] for m in meta], dtype=np.uint64)
    par = list(range(len(paths)))
    for i in range(len(paths) - 1):
        for j in np.nonzero(np.bitwise_count(np.bitwise_xor(h[i + 1:], h[i])) <= 4)[0]:
            par[find(par, i)] = find(par, i + 1 + int(j))
    reason = []
    for p, (size, _) in zip(paths, meta):
        if card[p]["hit"] == "True" or prot[p]["hit"] == "True":
            reason.append("hash_hit")
        elif card[p]["family"] or re.match(r"^G\d", Path(p).name) or size == (3680, 2760):
            reason.append("gopro_family")
        else:
            reason.append("")
    bad_groups = {find(par, i) for i, r in enumerate(reason) if r}
    rows, img, box = [], Counter(), Counter()
    for i, p in enumerate(paths):
        r = reason[i] or ("linked_to_excluded" if find(par, i) in bad_groups else "")
        q = Path(p)
        cls = [l.split()[0] for l in (q.parents[1] / "labels" / (q.stem + ".txt")).read_text().splitlines() if l.strip()]
        img[r or "kept"] += 1
        if not r:
            box.update(NAMES[c] for c in cls)
            img["kept_empty_label"] += not cls
        rows.append({"image": str(q.relative_to(ROOT)), "split": q.parts[-3], "group": find(par, i),
                     "status": "kept" if not r else "excluded", "reason": r})
    with open(QA / "filter_manifest.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    s = {"images": len(paths), "by_status": dict(img), "kept_boxes": dict(box),
         "kept_groups": len({r["group"] for r in rows if r["status"] == "kept"}),
         "label_meaning_reviewed": False}
    (QA / "filter_summary.json").write_text(json.dumps(s, indent=1), encoding="utf-8")
    print(json.dumps(s, indent=1))


if __name__ == "__main__":
    main()
