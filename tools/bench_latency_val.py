"""Inference-only pipeline latency on CARD VALIDATION images (Stage 56 check, 2026-11-20).

    venv\\Scripts\\python.exe tools\\bench_latency_val.py ^
        --config perception/config_card_candidate_laptop.yaml ^
        --frames data/road_hazards_card_v4/images/val --n 300 --warmup 10 --seed 0 ^
        --out review/stage56_checks/latency_2026-11-20.json

Runs the same per-frame path as detect_stream.py (CombinedDetector.predict -> PerceptionFSM.update),
one frame at a time, batch 1, fp32, on the default device. Config and FSM are read, never changed.

Per-stage timings (ms):
  decode_ms   cv2.imread of the JPEG from disk (stand-in for acquisition; NOT camera/Wi-Fi time)
  hazard_ms   hazard NamespacedDetector.predict (pre + inference + post)
  coco_ms     COCO NamespacedDetector.predict (pre + inference + post)
  fsm_ms      PerceptionFSM.update
  total_ms    detector + FSM, same definition as total_ms in detect_stream.py
  total_with_decode_ms  decode + total_ms
Throughput: timed frames / wall time of the timed loop (sequential, includes decode).

Frames: --n + --warmup distinct images drawn with random.Random(seed) from the sorted val listing.
The first --warmup are run untimed, the remaining --n are timed. Paths containing "test" are refused.
Refuses to start while a yolo.exe training process is running, and never overwrites --out.
"""
import argparse
import csv
import json
import platform
import random
import subprocess
import sys
import time
from pathlib import Path

import cv2
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from perception.detectors import CombinedDetector  # noqa: E402
from perception.fsm import FsmConfig, PerceptionFSM  # noqa: E402
from perception.latency import summarize  # noqa: E402


def training_running():
    try:
        out = subprocess.run(["tasklist", "/fi", "imagename eq yolo.exe"], capture_output=True, text=True).stdout
        return "yolo.exe" in out.lower()
    except OSError:
        return False


def nvidia_smi():
    try:
        return subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total",
                               "--format=csv,noheader"], capture_output=True, text=True).stdout.strip()
    except OSError:
        return "nvidia-smi not available"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="perception/config_card_candidate_laptop.yaml")
    ap.add_argument("--frames", default="data/road_hazards_card_v4/images/val")
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--warmup", type=int, default=10)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    out = Path(args.out)
    if out.exists():
        sys.exit(f"{out} exists; refusing to overwrite")
    frames_dir = Path(args.frames)
    if "test" in str(frames_dir).replace("\\", "/").lower():
        sys.exit("refusing: frames path looks like a test split")
    if training_running():
        sys.exit("refusing: a yolo.exe training process is running")

    cfg = yaml.safe_load((ROOT / args.config).read_text(encoding="utf-8"))
    hz, cc = cfg["hazard"], cfg["coco"]
    detector = CombinedDetector({**hz, "weights": ROOT / hz["weights"]}, {**cc, "weights": ROOT / cc["weights"]})
    fsm = PerceptionFSM(FsmConfig.from_dict(cfg["fsm"]))

    listing = sorted(p for p in (ROOT / frames_dir).iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
    picked = random.Random(args.seed).sample(listing, args.warmup + args.n)
    warm, timed = picked[:args.warmup], picked[args.warmup:]

    t_start = time.perf_counter()
    for p in warm:
        f = cv2.imread(str(p))
        dets, _, _ = detector.predict(f)
        fsm.update(dets, time.perf_counter() - t_start)

    rows = []
    loop0 = time.perf_counter()
    for p in timed:
        d0 = time.perf_counter()
        f = cv2.imread(str(p))
        if f is None:
            sys.exit(f"unreadable frame {p}")
        dec = (time.perf_counter() - d0) * 1000.0
        t0 = time.perf_counter()
        dets, h_ms, c_ms = detector.predict(f)
        t1 = time.perf_counter()
        state, _ = fsm.update(dets, t1 - t_start)
        f_ms = (time.perf_counter() - t1) * 1000.0
        total = (time.perf_counter() - t0) * 1000.0
        rows.append({"image": p.name, "w": f.shape[1], "h": f.shape[0], "decode_ms": dec, "hazard_ms": h_ms,
                     "coco_ms": c_ms, "fsm_ms": f_ms, "total_ms": total, "total_with_decode_ms": dec + total,
                     "n_dets": len(dets), "state": state})
    wall = time.perf_counter() - loop0

    import torch
    import ultralytics
    stages = ["decode_ms", "hazard_ms", "coco_ms", "fsm_ms", "total_ms", "total_with_decode_ms"]
    res = {
        "config": args.config, "hazard_weights": hz["weights"], "hazard_imgsz": hz["imgsz"],
        "coco_weights": cc["weights"], "coco_imgsz": cc["imgsz"],
        "frames_dir": str(frames_dir), "split": "val (CARD v4 place split)", "seed": args.seed,
        "n_timed": len(rows), "n_warmup": len(warm),
        "frame_sizes": sorted({f"{r['w']}x{r['h']}" for r in rows}),
        "stages": {s: summarize([r[s] for r in rows]) for s in stages},
        "throughput": {"timed_loop_wall_s": round(wall, 3), "fps_sequential": round(len(rows) / wall, 2)},
        "env": {"gpu_nvidia_smi": nvidia_smi(),
                "torch": torch.__version__, "torch_cuda": torch.version.cuda,
                "cudnn": torch.backends.cudnn.version() if torch.cuda.is_available() else None,
                "cuda_available": torch.cuda.is_available(),
                "device": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu",
                "ultralytics": ultralytics.__version__, "python": platform.python_version(),
                "os": platform.platform()},
        "note": "Dev laptop, not pod hardware. Inference-only on still JPEGs: no camera capture, Wi-Fi, "
                "rendering or actuation. Not an A2/A3 measurement.",
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    with open(out.with_suffix(".frames.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(json.dumps(res, indent=1))
    print("BENCH DONE")


if __name__ == "__main__":
    main()
