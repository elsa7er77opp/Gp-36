"""Loader / window-label / split tests for tools/imu_public_eval.py (synthetic CSVs in a temp folder; numpy only).

Run: venv\\Scripts\\python -m unittest tests.test_imu_public_eval -v
"""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
import imu_public_eval as E  # noqa: E402


def write_rec(d, n_rows, bump_rows=(), bad_rows=()):
    d.mkdir(parents=True)
    ch = ["timestamp", "acc_z_above_suspension", "gyro_x_above_suspension", "gyro_y_above_suspension", "speed"]
    rng = np.random.default_rng(0)
    for side in ("left", "right"):
        with open(d / f"dataset_gps_mpu_{side}.csv", "w") as f:
            f.write(",".join(ch) + "\n")
            for i in range(n_rows):
                f.write(f"{i},{1 + 0.01 * rng.standard_normal()},{rng.standard_normal()},{rng.standard_normal()},10\n")
    names = ["no_speed_bump", "speed_bump_asphalt", "speed_bump_cobblestone", "good_road_left", "regular_road_left",
             "bad_road_left", "good_road_right", "regular_road_right", "bad_road_right"]
    with open(d / "dataset_labels.csv", "w") as f:
        f.write(",".join(names) + "\n")
        for i in range(n_rows):
            b = i in bump_rows
            bad = i in bad_rows
            row = [0 if b else 1, 1 if b else 0, 0, 0 if bad else 1, 0, 1 if bad else 0, 0 if bad else 1, 0, 1 if bad else 0]
            f.write(",".join(map(str, row)) + "\n")


class TestPublicEval(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        base = Path(cls.tmp.name)
        for n in range(1, 10):
            write_rec(base / f"PVS {n}", 400, bump_rows=range(100, 160), bad_rows=range(250, 350))
        cls.base = base

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_loader_shapes_and_labels(self):
        X, lab, sp = E.load_recording(1, self.base)
        self.assertEqual(X.shape, (400, 6))
        self.assertEqual(int(lab["bump"].sum()), 60)
        self.assertEqual(int(lab["bad_road_left"].sum()), 100)

    def test_missing_column_is_an_error(self):
        p = self.base / "bad.csv"
        p.write_text("a,b\n1,2\n")
        with self.assertRaises(KeyError):
            E.read_columns(p, ["a", "c"])

    def test_window_labels_come_from_samples_not_recording(self):
        _, lab, _ = E.load_recording(1, self.base)
        self.assertEqual(E.window_labels(lab, 100, 50, "A"), "bump")
        self.assertEqual(E.window_labels(lab, 0, 50, "A"), "no_bump")
        self.assertIsNone(E.window_labels(lab, 140, 100, "A"))          # 20 % bump -> ambiguous, dropped
        self.assertEqual(E.window_labels(lab, 260, 50, "B"), "pothole_proxy")
        self.assertEqual(E.window_labels(lab, 0, 50, "B"), "smooth")

    def test_leave_one_vehicle_out_has_no_leak(self):
        folds = E.vehicle_folds(list(range(1, 10)))
        self.assertEqual(len(folds), 3)
        seen = []
        for veh, train, test in folds:
            self.assertFalse(set(train) & set(test))
            self.assertTrue(all(E.VEHICLE[r] == veh for r in test))
            self.assertTrue(all(E.VEHICLE[r] != veh for r in train))
            seen += test
        self.assertEqual(sorted(seen), list(range(1, 10)))              # every recording tested exactly once

    def test_windows_carry_their_recording(self):
        recs = {n: E.load_recording(n, self.base) for n in (1, 4)}
        F, y, rid, sp = E.make_windows(recs, 50, "A")
        self.assertEqual(len(F), len(y))
        self.assertEqual(set(rid), {1, 4})
        self.assertEqual(F.shape[1], 16)


if __name__ == "__main__":
    unittest.main(verbosity=2)
