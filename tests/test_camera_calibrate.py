"""Test tools/camera_calibrate.py on SYNTHETIC rendered checkerboards with a known camera (P6.1).
No webcam or device is opened. Tolerances below are test tolerances, not project calibration limits (A8 pending)."""
import sys
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

import helpers  # noqa: F401

sys.path.insert(0, str(helpers.ROOT / "tools"))
import camera_calibrate as cc  # noqa: E402

COLS, ROWS, SQ = 9, 6, 25.0          # inner corners, mm
W, H = 960, 720
K_TRUE = np.array([[800.0, 0, 480], [0, 800.0, 360], [0, 0, 1]])


def board_image(px_per_mm=4):
    sq = int(SQ * px_per_mm)
    img = np.full(((ROWS + 3) * sq, (COLS + 3) * sq), 255, np.uint8)   # 1 white square margin each side
    for r in range(ROWS + 1):
        for c in range(COLS + 1):
            if (r + c) % 2 == 0:
                y, x = (r + 1) * sq, (c + 1) * sq
                img[y:y + sq, x:x + sq] = 0
    return img, px_per_mm


def render(rvec, tvec):
    """Warp the flat board into a camera with K_TRUE, no distortion. Board pixel (u,v) -> plane mm (u/ppm - SQ*2, ...)."""
    b, ppm = board_image()
    R, _ = cv2.Rodrigues(np.array(rvec, float))
    off = 2 * SQ                                   # first inner corner sits 2 squares from the image edge
    A = np.array([[1 / ppm, 0, -off], [0, 1 / ppm, -off], [0, 0, 1]])   # board px -> plane mm (z=0)
    Hm = K_TRUE @ np.column_stack([R[:, 0], R[:, 1], np.array(tvec, float)]) @ A
    return cv2.warpPerspective(b, Hm, (W, H), flags=cv2.INTER_LINEAR, borderValue=128)


POSES = [([0.0, 0.0, 0.0], [-100, -60, 600]), ([0.3, 0.0, 0.0], [-100, -60, 650]),
         ([0.0, 0.35, 0.0], [-120, -60, 650]), ([-0.25, 0.2, 0.1], [-90, -80, 700]),
         ([0.2, -0.3, -0.1], [-110, -50, 620]), ([0.0, 0.0, 0.4], [-60, -110, 700]),
         ([0.35, 0.25, 0.0], [-120, -70, 720])]


class TestCameraCalibrate(unittest.TestCase):
    def test_recovers_known_camera(self):
        with tempfile.TemporaryDirectory() as d:
            for k, (r, t) in enumerate(POSES):
                cv2.imwrite(str(Path(d) / f"b{k}.png"), render(r, t))
            cv2.imwrite(str(Path(d) / "blank.png"), np.full((H, W), 200, np.uint8))
            res = cc.calibrate(sorted(Path(d).glob("*.png")), COLS, ROWS, SQ)
        K = np.array(res["K"])
        self.assertEqual(res["used"], len(POSES))
        self.assertEqual(res["rejected"][0]["why"], "board not found")
        self.assertLess(abs(K[0, 0] - 800) / 800, 0.02)
        self.assertLess(abs(K[1, 1] - 800) / 800, 0.02)
        self.assertLess(abs(K[0, 2] - 480), 10)
        self.assertLess(abs(K[1, 2] - 360), 10)
        self.assertLess(res["rms_px"], 1.0)
        print(f"\n  [synthetic] fx {K[0,0]:.1f} fy {K[1,1]:.1f} cx {K[0,2]:.1f} cy {K[1,2]:.1f} rms {res['rms_px']:.3f} px")

    def test_too_few_images(self):
        with tempfile.TemporaryDirectory() as d:
            cv2.imwrite(str(Path(d) / "b.png"), render(*POSES[0]))
            with self.assertRaises(RuntimeError):
                cc.calibrate([Path(d) / "b.png"], COLS, ROWS, SQ)


if __name__ == "__main__":
    unittest.main()
