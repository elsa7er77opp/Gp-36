"""camera_calibrate.py - pinhole + distortion calibration from checkerboard IMAGE FILES (P6.1, A8 / A4 input).

Reads image files only; never opens a webcam, COM port or any device (a number or /dev path as --images is refused).
Output JSON (never overwritten): camera matrix K, distortion (k1 k2 p1 p2 k3), image size, RMS reprojection
error (px), per-image errors, images used/rejected, board spec, date, script version. Acceptance limits for
calibration are NOT defined yet (A8: owner approval after hardware inventory) - this script only measures.

Usage:
  venv\\Scripts\\python tools\\camera_calibrate.py --images <folder> --cols 9 --rows 6 --square_mm 25 --out <file.json>
  (--cols/--rows = INNER corners per row/column of the printed board)
"""
import argparse, json, sys, time
from pathlib import Path

import cv2
import numpy as np

VERSION = "stage61-1"


def find_corners(gray, pattern):
    ok, c = cv2.findChessboardCorners(gray, pattern, cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE)
    if not ok:
        return None
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 1e-4)
    return cv2.cornerSubPix(gray, c, (11, 11), (-1, -1), crit)


def calibrate(paths, cols, rows, square_mm):
    pattern = (cols, rows)
    obj = np.zeros((cols * rows, 3), np.float32)
    obj[:, :2] = np.mgrid[0:cols, 0:rows].T.reshape(-1, 2) * square_mm
    objpts, imgpts, used, rejected, size = [], [], [], [], None
    for p in paths:
        im = cv2.imread(str(p), cv2.IMREAD_GRAYSCALE)
        if im is None:
            rejected.append((str(p), "unreadable")); continue
        if size is None:
            size = im.shape[::-1]
        elif im.shape[::-1] != size:
            rejected.append((str(p), "different size")); continue
        c = find_corners(im, pattern)
        if c is None:
            rejected.append((str(p), "board not found")); continue
        objpts.append(obj); imgpts.append(c); used.append(str(p))
    if len(used) < 3:
        raise RuntimeError(f"need >= 3 images with the board found, got {len(used)}")
    rms, K, dist, rvecs, tvecs = cv2.calibrateCamera(objpts, imgpts, size, None, None)
    per = []
    for o, i, r, t in zip(objpts, imgpts, rvecs, tvecs):
        proj, _ = cv2.projectPoints(o, r, t, K, dist)
        per.append(float(np.sqrt(np.mean(np.sum((proj - i) ** 2, axis=2)))))
    return dict(version=VERSION, date=time.strftime("%Y-%m-%d %H:%M:%S"), board=dict(inner_cols=cols, inner_rows=rows,
                square_mm=square_mm), image_size_wh=list(size), K=K.tolist(), dist=dist.ravel().tolist(),
                rms_px=float(rms), per_image_rms_px=dict(zip(used, per)), used=len(used),
                rejected=[dict(file=f, why=w) for f, w in rejected])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", required=True, help="folder of checkerboard image files")
    ap.add_argument("--cols", type=int, required=True)
    ap.add_argument("--rows", type=int, required=True)
    ap.add_argument("--square_mm", type=float, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.images.isdigit() or a.images.startswith(("/dev", "COM", "rtsp:", "http:")):
        sys.exit("REFUSED: image files only, no camera/device/stream.")
    folder = Path(a.images)
    paths = sorted(p for p in folder.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".bmp"))
    out = Path(a.out)
    if out.exists():
        sys.exit(f"{out} exists - not overwritten")
    res = calibrate(paths, a.cols, a.rows, a.square_mm)
    res["images_folder"] = str(folder)
    out.parent.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(out, "w"), indent=2)
    print(f"used {res['used']} images, rms {res['rms_px']:.3f} px -> {out}")


if __name__ == "__main__":
    main()
