"""Stage 66 (T1/T2): build, verify and gate the two NEW training-data additions. CPU only, no training.

Scope: review/plan_W10/PROMPT_TRAINING_T1_T2.md (owner approval 2026-11-26 18:48).
Source data is read only. Output goes to NEW folders under data/incoming_2026-11-26/ only.

  build    build sb15_clean_958x960 (for D1) and hrp4k_clean_958x960 (for D2), then QA both variants
  verify   D1|D2  re-check a built folder against its manifest (used by the queue .bat before training)
  decide   apply the written T1 accept rule to runs/card_C_11n_tgt_sb15_s0_CARDVAL.txt
           exit 0 = T1 accepted (D2 base = D1), 3 = not accepted (D2 base = baseline data), 1 = error

Rules implemented (prompt text in quotes):
- sb15: "Map Speed-Bump -> speed_bump", every image with a Rumble Strip box is EXCLUDED. sb15 was exported
  stretched to 640x640; it is un-stretched to 16:9 first (same assumption as STATUS Stage v5_all), then
  letterboxed to 958x960 like vilnius_clean.
- HRP4K: 3840x2160 letterboxed to 958x960; boxes whose sqrt(w*h) in pixels is below the smallest box present
  in CARD v4 train are dropped (threshold and count reported); hazard-free images kept with empty labels.
- Near-duplicate groups: union-find over dHash <= 4 inside each new source; one image kept per group
  (the one with most kept boxes, then the smallest name).
- Leak: each new image (source pixels AND its 958x960 output) vs CARD v4 val/test + protected r2 val/test +
  guard (BD87, parts val/test), project rule of tools/leak_check.py: SHA-256 exact, or under the same
  flip/rotation dHash <= 4 AND pHash <= 10 (dHash alone gave false hits on unrelated road scenes in the smoke
  test) -> the image AND its whole
  near-duplicate group are removed. The same check vs CARD v4 train + card_add (the baseline training data)
  removes duplicates of images already trained on. Hits on r2 train are reported only (not an eval set).
- Nothing writes .npy caches. Outputs are refused if the folder already exists.
"""
import argparse
import hashlib
import json
import random
import re
import shutil
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from gp36data.hashing import dhash, phash  # noqa: E402

DIHEDRAL = [None, Image.FLIP_LEFT_RIGHT, Image.FLIP_TOP_BOTTOM, Image.ROTATE_90, Image.ROTATE_180,
            Image.ROTATE_270, Image.TRANSPOSE, Image.TRANSVERSE]

IN23 = ROOT / "data/incoming_2026-11-23"
OUT = ROOT / "data/incoming_2026-11-26"
QA = ROOT / "review/stage66_t1t2"
CARD = ROOT / "data/road_hazards_card_v4"
CARD_ADD = ROOT / "data/road_hazards_card_add"
CARD_H = ROOT / "review/stage62/vilnius_qa/card_v4_hashes.npz"
PROT_H = ROOT / "review/old/new_data_r3/protected_hashes.npz"
SB15 = IN23 / "rf_speedbump_v15/extracted"
HRP = IN23 / "hrp4k/extracted/HRP4K"
W, H = 958, 960
PAD = (114, 114, 114)
EXT = {".jpg", ".jpeg", ".png"}
LIMIT = 0  # --limit N: smoke test on the first N source images (use with --out-root in the scratchpad)
NAMES = {"D1": "sb15_clean_958x960", "D2": "hrp4k_clean_958x960"}
T1_RUN = "card_C_11n_tgt_sb15_s0"
BASE = {"pothole": 0.750, "speed_bump": 0.726}  # card_C_11n_tgt_s0 on CARD v4 val (runs/card_C_11n_tgt_s0_CARDVAL.txt)


def rel(p):
    try:
        return str(Path(p).relative_to(ROOT))
    except ValueError:
        return str(p)


# ---------------------------------------------------------------- geometry
def remap(box, sw, sh, min_side_px=0.0):
    """YOLO box in a source image of size (sw, sh) -> YOLO box after letterboxing to WxH, or None."""
    x, y, w, h = box
    s = min(W / sw, H / sh)
    nw, nh = round(sw * s), round(sh * s)
    ox, oy = (W - nw) // 2, (H - nh) // 2
    x1 = max(0.0, (x - w / 2) * nw + ox)
    y1 = max(0.0, (y - h / 2) * nh + oy)
    x2 = min(float(W), (x + w / 2) * nw + ox)
    y2 = min(float(H), (y + h / 2) * nh + oy)
    bw, bh = x2 - x1, y2 - y1
    if bw < 2 or bh < 2 or (bw * bh) ** 0.5 < min_side_px:
        return None
    return (x1 + x2) / 2 / W, (y1 + y2) / 2 / H, bw / W, bh / H


def letterbox(im, sw, sh):
    """Resize the image as if it were sw x sh (un-stretch), then letterbox to W x H."""
    s = min(W / sw, H / sh)
    nw, nh = round(sw * s), round(sh * s)
    out = Image.new("RGB", (W, H), PAD)
    out.paste(im.resize((nw, nh), Image.Resampling.BILINEAR), ((W - nw) // 2, (H - nh) // 2))
    return out


# ---------------------------------------------------------------- labels
def read_yolo(p):
    """-> list of (cls, x, y, w, h), list of problems."""
    boxes, bad = [], []
    if not p.exists():
        return boxes, ["missing_label_file"]
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        t = line.split()
        if not t:
            continue
        if len(t) != 5:
            bad.append("wrong_columns")
            continue
        try:
            c, x, y, w, h = int(t[0]), *map(float, t[1:])
        except ValueError:
            bad.append("not_numeric")
            continue
        boxes.append((c, x, y, w, h))
    return boxes, bad


def check_label_file(p, n_cls=2):
    boxes, bad = read_yolo(p)
    for c, x, y, w, h in boxes:
        if not 0 <= c < n_cls:
            bad.append("bad_class")
        if w <= 0 or h <= 0:
            bad.append("zero_size")
        if x - w / 2 < -1e-3 or y - h / 2 < -1e-3 or x + w / 2 > 1 + 1e-3 or y + h / 2 > 1 + 1e-3:
            bad.append("outside_image")
    return boxes, bad


# ---------------------------------------------------------------- hashes
def d8(im):
    """dHash and pHash under the 8 flips/rotations -> array (2, 8)."""
    im = im.convert("RGB")
    tr = [im if t is None else im.transpose(t) for t in DIHEDRAL]
    return np.array([[dhash(x) for x in tr], [phash(x) for x in tr]], dtype=np.uint64)


def ref_hashes():
    """Reference dHash sets: eval (must never leak) and base train (duplicates of what is trained already)."""
    z1, z2 = np.load(CARD_H), np.load(PROT_H)
    ids1 = np.array([str(i) for i in z1["id"]])
    ids2 = np.array([str(i) for i in z2["id"]])
    pre1 = np.array([i.split(":")[0] for i in ids1])
    pre2 = np.array([i.split(":")[0] for i in ids2])
    ev1 = np.isin(pre1, ["card_val", "card_test"])
    ev2 = np.isin(pre2, ["val", "test", "guard"])
    eval_d = np.stack([np.concatenate([z1[k][ev1], z2[k][ev2]]) for k in ("dhash", "phash")])
    eval_id = np.concatenate([ids1[ev1], np.char.add("r2/", ids2[ev2])])
    # sha256 arrays are aligned with ids only when their lengths match; otherwise (protected npz holds every
    # SHA of every split, unaligned) the exact check relies on dHash: an exact copy has dHash distance 0.
    def sha_of(z, mask):
        return set(z["sha256"][mask].tolist()) if len(z["sha256"]) == len(z["id"]) else set()
    sha_eval = sha_of(z1, ev1) | sha_of(z2, ev2)
    tr1 = pre1 == "train"
    add = sorted(p for p in (CARD_ADD / "images/train").iterdir() if p.suffix.lower() in EXT)
    def dp(p):
        with Image.open(p) as im:
            im = im.convert("RGB")
            return dhash(im), phash(im)
    with ThreadPoolExecutor(8) as ex:
        add_d = np.array(list(ex.map(dp, add)), dtype=np.uint64).T
    add_sha = {hashlib.sha256(p.read_bytes()).hexdigest() for p in add}
    base_d = np.concatenate([np.stack([z1["dhash"][tr1], z1["phash"][tr1]]), add_d], axis=1)
    base_id = np.concatenate([ids1[tr1], np.array(["card_add:" + p.name for p in add])])
    sha_base = sha_of(z1, tr1) | add_sha
    r2tr = pre2 == "train"
    return {"eval": (eval_d, eval_id, sha_eval), "base": (base_d, base_id, sha_base),
            "r2train": (np.stack([z2["dhash"][r2tr], z2["phash"][r2tr]]), ids2[r2tr], sha_of(z2, r2tr)),
            "counts": {"eval_hashes": int(eval_d.shape[1]), "base_train_hashes": int(base_d.shape[1]),
                       "r2_train_hashes": int(r2tr.sum())}}


def match(h8, sha, ref):
    """Project leak rule (tools/leak_check.py, tools/build_part.py): SHA-256 exact, or under the SAME
    flip/rotation dHash <= 4 AND pHash <= 10. Returns '' when there is no hit."""
    d, ids, shas = ref
    if sha and sha in shas:
        return "exact"
    D = np.stack([np.bitwise_count(np.bitwise_xor(d[0], v)) for v in h8[0]])
    P = np.stack([np.bitwise_count(np.bitwise_xor(d[1], v)) for v in h8[1]])
    near = ((D <= 4) & (P <= 10)).any(axis=0)
    if not near.any():
        return ""
    j = int(np.nonzero(near)[0][0])
    t = int(np.argmin(D[:, j] + P[:, j]))
    return f"d{int(D[t, j])}p{int(P[t, j])}:{ids[j]}"


def union_groups(h):
    parent = list(range(len(h)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for i in range(len(h) - 1):
        for j in np.nonzero(np.bitwise_count(np.bitwise_xor(h[i + 1:], h[i])) <= 4)[0]:
            parent[find(i)] = find(i + 1 + int(j))
    return [find(i) for i in range(len(h))]


def greedy_keep(h, order):
    """Alternative count only: keep an image unless it is within dHash 4 of an already kept image."""
    kept = []
    for i in order:
        if not kept or np.min(np.bitwise_count(np.bitwise_xor(h[kept], h[i]))) > 4:
            kept.append(i)
    return len(kept)


# ---------------------------------------------------------------- sources
def sb15_items():
    names = ["Rumble Strip", "Speed-Bump"]
    items = []
    for s in ("train", "valid", "test"):
        for f in sorted((SB15 / s / "images").iterdir()):
            if f.suffix.lower() not in EXT:
                continue
            boxes, bad = read_yolo(SB15 / s / "labels" / (f.stem + ".txt"))
            items.append({"src": f, "split": s, "boxes": boxes, "bad": bad,
                          "out": "sb15_" + re.sub(r"[^A-Za-z0-9_.-]", "_", f.stem),
                          "drop_reason": "rumble_strip" if any(names[b[0]] == "Rumble Strip" for b in boxes) else ""})
    return items, {"Speed-Bump": 1}, (16, 9)


def hrp_items():
    items = []
    for s in ("train", "valid", "test"):
        for f in sorted((HRP / s / "images").iterdir(), key=lambda p: (len(p.stem), p.stem)):
            if f.suffix.lower() not in EXT:
                continue
            boxes, bad = read_yolo(HRP / s / "labels" / (f.stem + ".txt"))
            items.append({"src": f, "split": s, "boxes": boxes, "bad": bad, "out": f"hrp_{s}_{f.stem}", "drop_reason": ""})
    return items, {"pothole": 0}, None


def card_min_box_px():
    vals = []
    for p in (CARD / "labels/train").glob("*.txt"):
        for _, _, _, w, h in read_yolo(p)[0]:
            vals.append((w * W * h * H) ** 0.5)
    return float(min(vals)), len(vals)


# ---------------------------------------------------------------- build one source
def build_source(tag, items, cmap, src_names, unstretch, refs, min_px, out_dir, log):
    """Process one source into out_dir. Returns a report dict."""
    rep = {"source_images": len(items), "label_problems": Counter()}
    if LIMIT:
        items = items[:LIMIT]
    for it in items:
        rep["label_problems"].update(it["bad"])
    cand = [it for it in items if not it["drop_reason"]]
    rep["excluded_rumble_strip_images"] = sum(it["drop_reason"] == "rumble_strip" for it in items)

    def prep(it):
        with Image.open(it["src"]) as im:
            im = im.convert("RGB")
            sw, sh = im.size
            if unstretch:  # sb15: assume 16:9 source, keep the stored height
                sw = round(sh * unstretch[0] / unstretch[1])
            lines, dropped_small = [], 0
            for c, x, y, w, h in it["boxes"]:
                name = src_names[c]
                if name not in cmap:
                    continue
                b = remap((x, y, w, h), sw, sh, min_px)
                if b is None:
                    dropped_small += 1
                    continue
                lines.append((cmap[name],) + b)
            sha_src = hashlib.sha256(it["src"].read_bytes()).hexdigest()
            h_src, h_out = d8(im), d8(letterbox(im, sw, sh))
        return (sw, sh), lines, dropped_small, sha_src, h_src, h_out

    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(prep, cand))
    for it, r in zip(cand, res):
        it["geom"], it["lines"], it["small"], it["sha"], it["h_src"], it["h_out"] = r
        it["dh"] = it["h_src"][0][0]
    rep["boxes_dropped_small_or_degenerate"] = sum(it["small"] for it in cand)
    rep["images_with_a_dropped_box"] = sum(it["small"] > 0 for it in cand)
    # leak / duplicate matches (source pixels and the 958x960 output)
    for it in cand:
        for key in ("eval", "base", "r2train"):
            m = match(it["h_src"], it["sha"], refs[key]) or match(it["h_out"], "", refs[key])
            it[key] = m
    # near-duplicate groups inside the source
    h = np.array([it["dh"] for it in cand], dtype=np.uint64)
    g = union_groups(h)
    for it, gi in zip(cand, g):
        it["group"] = gi
    sizes = Counter(g)
    rep["near_duplicate_groups"] = len(sizes)
    rep["largest_group"] = max(sizes.values(), default=0)
    bad_groups = {it["group"] for it in cand if it["eval"]}
    rep["eval_hits"] = [{"image": str(it["src"].relative_to(ROOT)), "match": it["eval"]} for it in cand if it["eval"]]
    rep["groups_removed_for_eval_hits"] = len(bad_groups)
    rep["images_removed_with_eval_groups"] = sum(it["group"] in bad_groups for it in cand)
    rep["base_train_duplicates_removed"] = sum(bool(it["base"]) and it["group"] not in bad_groups for it in cand)
    rep["r2_train_matches_reported_only"] = sum(bool(it["r2train"]) for it in cand)
    pool = [it for it in cand if it["group"] not in bad_groups and not it["base"]]
    by_g = defaultdict(list)
    for it in pool:
        by_g[it["group"]].append(it)
    keep = sorted((max(v, key=lambda t: (len(t["lines"]), [-ord(ch) for ch in t["out"]])) for v in by_g.values()),
                  key=lambda t: t["out"])
    order = sorted(range(len(pool)), key=lambda i: (-len(pool[i]["lines"]), pool[i]["out"]))
    rep["alt_greedy_dedup_count_not_used"] = greedy_keep(np.array([t["dh"] for t in pool], dtype=np.uint64), order) if pool else 0
    (out_dir / "images/train").mkdir(parents=True)
    (out_dir / "labels/train").mkdir(parents=True)
    cls = Counter()
    rows = []
    for it in keep:
        ip = out_dir / "images/train" / (it["out"] + ".jpg")
        with Image.open(it["src"]) as im:
            letterbox(im.convert("RGB"), *it["geom"]).save(ip, quality=92)
        txt = "".join(f"{c} {x:.6f} {y:.6f} {w:.6f} {hh:.6f}\n" for c, x, y, w, hh in it["lines"])
        (out_dir / "labels/train" / (it["out"] + ".txt")).write_text(txt, encoding="utf-8")
        for ln in it["lines"]:
            cls[ln[0]] += 1
        rows.append({"file": ip.name, "bytes": ip.stat().st_size, "boxes": len(it["lines"]),
                     "source": str(it["src"].relative_to(ROOT)), "source_split": it["split"]})
    rep.update({"images_kept": len(keep), "images_hazard_free_kept": sum(r["boxes"] == 0 for r in rows),
                "boxes_kept": {"pothole": cls[0], "speed_bump": cls[1]},
                "bytes": sum(r["bytes"] for r in rows), "label_problems": dict(rep["label_problems"])})
    with open(out_dir / "manifest.csv", "w", encoding="utf-8", newline="") as f:
        f.write("file,bytes,boxes,source,source_split\n")
        for r in rows:
            f.write(f"{r['file']},{r['bytes']},{r['boxes']},{r['source']},{r['source_split']}\n")
    (out_dir / "build_report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    log(f"{tag}: kept {len(keep)} images, boxes {dict(cls)}")
    return rep


# ---------------------------------------------------------------- variant QA
def variant_dirs(variant, t1_accepted=None):
    base = [CARD_ADD / "images/train", CARD / "images/train"]
    if variant == "D1":
        return base + [OUT / NAMES["D1"] / "images/train"]
    d = base + ([OUT / NAMES["D1"] / "images/train"] if t1_accepted else [])
    return d + [OUT / NAMES["D2"] / "images/train"]


def variant_qa(tag, dirs, sheet_dirs):
    imgs = [p for d in dirs for p in sorted(d.iterdir()) if p.suffix.lower() in EXT]
    cls, bad, empty, names = Counter(), Counter(), 0, Counter()
    for p in imgs:
        boxes, b = check_label_file(p.parents[2] / "labels" / p.parent.name / (p.stem + ".txt"))
        bad.update(b)
        empty += not boxes
        cls.update(c for c, *_ in boxes)
        names[p.name] += 1
    npy = sum(1 for d in dirs for _ in d.glob("*.npy"))
    rep = {"train_dirs": [rel(d) for d in dirs], "images": len(imgs),
           "boxes": {"pothole": cls[0], "speed_bump": cls[1]}, "hazard_free_images": empty,
           "label_problems": dict(bad), "duplicate_file_names_across_dirs": sum(v > 1 for v in names.values()),
           "npy_cache_files": npy}
    rng = random.Random(0)
    for sname, pool in (("all", imgs), ("new_only", [p for d in sheet_dirs for p in sorted(d.iterdir()) if p.suffix.lower() in EXT])):
        pick = rng.sample(pool, min(50, len(pool)))
        sheet = Image.new("RGB", (10 * 194, 5 * 196), "black")
        for k, p in enumerate(pick):
            with Image.open(p) as im:
                t = im.convert("RGB").resize((192, 192))
            dr = ImageDraw.Draw(t)
            for c, x, y, w, h in read_yolo(p.parents[2] / "labels" / p.parent.name / (p.stem + ".txt"))[0]:
                dr.rectangle([(x - w / 2) * 192, (y - h / 2) * 192, (x + w / 2) * 192, (y + h / 2) * 192],
                             outline="red" if c == 0 else "yellow", width=2)
            sheet.paste(t, (k % 10 * 194 + 1, k // 10 * 196 + 2))
        sheet.save(QA / f"sheet_{tag}_{sname}_50.jpg", quality=85)
    return rep


# ---------------------------------------------------------------- commands
def free_gb():
    return shutil.disk_usage(ROOT).free / 1e9


def cmd_build():
    for n in NAMES.values():
        if (OUT / n).exists():
            sys.exit(f"BLOCKED: {OUT / n} already exists. Nothing was overwritten.")
    if free_gb() < 20:
        sys.exit(f"BLOCKED: free space {free_gb():.1f} GB < 20 GB")
    QA.mkdir(parents=True, exist_ok=True)
    logf = open(QA / "build_log.txt", "a", encoding="utf-8")

    def log(m):
        print(m, flush=True)
        logf.write(m + "\n")
        logf.flush()

    refs = ref_hashes()
    log(f"reference hashes: {refs['counts']}")
    min_px, nbox = card_min_box_px()
    log(f"CARD v4 train smallest box sqrt(w*h) = {min_px:.3f} px over {nbox} boxes (958x960 images)")
    report = {"reference_hashes": refs["counts"], "card_v4_train_min_box_sqrt_area_px": round(min_px, 3),
              "card_v4_train_boxes_scanned": nbox, "free_gb_before": round(free_gb(), 1)}
    it, cmap, us = sb15_items()
    report["sb15"] = build_source("sb15", it, cmap, ["Rumble Strip", "Speed-Bump"], us, refs, 0.0, OUT / NAMES["D1"], log)
    it, cmap, us = hrp_items()
    report["hrp4k"] = build_source("hrp4k", it, cmap, ["pothole"], us, refs, min_px, OUT / NAMES["D2"], log)
    report["D1"] = variant_qa("D1", variant_dirs("D1"), [OUT / NAMES["D1"] / "images/train"])
    report["D2_on_D1"] = variant_qa("D2_on_D1", variant_dirs("D2", True), [OUT / NAMES["D2"] / "images/train"])
    report["D2_on_base"] = variant_qa("D2_on_base", variant_dirs("D2", False), [OUT / NAMES["D2"] / "images/train"])
    report["free_gb_after"] = round(free_gb(), 1)
    (QA / "data_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    log("BUILD DONE -> " + rel(QA / "data_report.json"))


def cmd_verify(variant):
    d = OUT / NAMES[variant]
    if free_gb() < 20:
        print(f"STOP: free space {free_gb():.1f} GB < 20 GB")
        return 2
    man = d / "manifest.csv"
    if not man.exists():
        print(f"STOP: {man} missing")
        return 1
    rows = [ln.split(",") for ln in man.read_text(encoding="utf-8").splitlines()[1:]]
    files = {p.name: p.stat().st_size for p in (d / "images/train").iterdir()}
    bad = [r[0] for r in rows if files.get(r[0]) != int(r[1])]
    extra = set(files) - {r[0] for r in rows}
    labels_bad = 0
    for r in rows:
        labels_bad += bool(check_label_file(d / "labels/train" / (Path(r[0]).stem + ".txt"))[1])
    npy = sum(1 for _ in d.rglob("*.npy"))
    ok = not bad and not extra and not labels_bad and not npy
    print(f"{variant} {d.name}: {len(rows)} images in manifest, size mismatches {len(bad)}, extra files {len(extra)}, "
          f"label problems {labels_bad}, npy {npy}, free {free_gb():.1f} GB -> {'OK' if ok else 'STOP'}")
    return 0 if ok else 1


def parse_val(path):
    out = {}
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        t = line.split()
        if len(t) == 7 and t[0] in ("all", "pothole", "speed_bump"):
            try:
                out[t[0]] = {"images": int(t[1]), "instances": int(t[2]), "P": float(t[3]), "R": float(t[4]),
                             "mAP50": float(t[5]), "mAP50_95": float(t[6])}
            except ValueError:
                pass
    return out


def cmd_decide():
    p = ROOT / "runs" / f"{T1_RUN}_CARDVAL.txt"
    if not p.exists():
        print(f"ERROR: {p} missing")
        return 1
    v = parse_val(p)
    if not {"pothole", "speed_bump"} <= set(v):
        print(f"ERROR: could not read per-class rows from {p}")
        return 1
    bump, pot = v["speed_bump"]["mAP50"], v["pothole"]["mAP50"]
    acc = bump >= 0.746 and pot >= 0.740
    dec = {"run": T1_RUN, "rule": "speed_bump >= 0.746 AND pothole >= 0.740 (STATUS, written before launch)",
           "speed_bump": bump, "pothole": pot, "accepted": acc,
           "D2_base": "D1 (CARD v4 train + card_add + sb15_clean)" if acc else "baseline (CARD v4 train + card_add)",
           "T2_bump_floor": round(bump - 0.010, 3) if acc else 0.716}
    (ROOT / "runs" / "stage66_T1_decision.json").write_text(json.dumps(dec, indent=1), encoding="utf-8")
    print(json.dumps(dec))
    return 0 if acc else 3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "verify", "decide"])
    ap.add_argument("variant", nargs="?", choices=["D1", "D2"])
    ap.add_argument("--out-root", help="smoke test only: build into this folder instead of data/incoming_2026-11-26")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    global OUT, QA, LIMIT
    if a.out_root:
        OUT, QA = Path(a.out_root) / "data", Path(a.out_root) / "qa"
    LIMIT = a.limit
    if a.cmd == "build":
        cmd_build()
    elif a.cmd == "verify":
        sys.exit(cmd_verify(a.variant))
    else:
        sys.exit(cmd_decide())


if __name__ == "__main__":
    main()
