"""Stage 61 (P4.1) - run CombinedDetector (CPU) + IoUTracker on recorded permitted footage (CARD VAL only).

Sources:
  --video runs/demo/val_clip.mp4        (every 7th CARD val image, built by tools/make_val_clip.py, name order)
  --sequence Italy__avetrana_1          (val images of one sequence in NUMERIC frame order)
Descriptive statistics only (tracks, lengths, fragments). No GT track ids exist, so no tracking-quality metric
(MOTA/IDF1) can be computed; no limits are defined yet (A7 pending). Never overwrites (--out gets a timestamp).
"""
import argparse, csv, json, re, statistics, sys, time
from collections import defaultdict
from pathlib import Path

import cv2
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from perception.detectors import CombinedDetector  # noqa: E402
from perception.tracking import IoUTracker  # noqa: E402


def frames_from(a):
    if a.video:
        cap = cv2.VideoCapture(a.video)
        fps = cap.get(cv2.CAP_PROP_FPS) or 10.0
        k = 0
        while True:
            ok, fr = cap.read()
            if not ok:
                break
            yield k, k / fps, fr
            k += 1
    else:
        d = ROOT / "data/road_hazards_card_v4/images/val"
        imgs = [p for p in d.glob(f"{a.sequence}__*.jpg")]
        num = lambda p: int(re.findall(r"(\d+)$", p.stem)[0])
        imgs.sort(key=num)
        for k, p in enumerate(imgs[: a.max_frames]):
            yield k, k / a.fps, cv2.imread(str(p))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video")
    ap.add_argument("--sequence")
    ap.add_argument("--max_frames", type=int, default=10**9)
    ap.add_argument("--fps", type=float, default=10.0, help="nominal fps for image sequences (time stamps only)")
    ap.add_argument("--config", default="perception/config_card_candidate_laptop.yaml")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    src = (a.video or a.sequence or "").lower()
    if not src or "test" in src:
        sys.exit("REFUSED: give --video or --sequence; VAL/permitted footage only.")
    out = Path(a.out)
    if out.exists():
        out = Path(f"{a.out}_{time.strftime('%Y%m%d-%H%M%S')}")
    out.mkdir(parents=True)
    cfg = yaml.safe_load(open(ROOT / a.config))
    det = CombinedDetector(cfg["hazard"], cfg["coco"], device="cpu")
    tr = IoUTracker()
    t0 = time.time()
    n_frames = n_dets = 0
    with open(out / "tracked.csv", "w", newline="") as f:
        wr = csv.writer(f); wr.writerow(["frame", "t_s", "label", "conf", "x1", "y1", "x2", "y2", "track_id"])
        for k, t, fr in frames_from(a):
            dets, _, _ = det.predict(fr)
            for o in tr.update(dets, t):
                wr.writerow([k, f"{t:.2f}", o.label, f"{o.conf:.3f}", *[f"{v:.1f}" for v in o.xyxy], o.track_id])
            n_frames += 1; n_dets += len(dets)
    per = defaultdict(list)
    for x in tr.all_tracks():
        per[x.label].append(len(x.history))
    summ = dict(source=a.video or a.sequence, config=a.config, device="cpu", tracker="IoUTracker",
                tracker_params=dict(iou_min=tr.iou_min, max_age=tr.max_age, min_hits=tr.min_hits),
                frames=n_frames, detections=n_dets, seconds=round(time.time() - t0, 1),
                per_label={lb: dict(tracks=len(v), detections=sum(v), single_frame_tracks=sum(1 for x in v if x == 1),
                                    median_len=statistics.median(v), max_len=max(v)) for lb, v in sorted(per.items())},
                note="descriptive only; no GT track ids; simulation of the live path on recorded val images, CPU")
    json.dump(summ, open(out / "summary.json", "w"), indent=2)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
