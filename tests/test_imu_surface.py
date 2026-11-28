"""Tests for perception/imu_surface.py (P5.1). SYNTHETIC data only - not evidence for A6."""
import unittest

import numpy as np

import helpers  # noqa: F401  (sets sys.path)

from perception import imu_surface as im


def dataset(rec_ids, per_class=1):
    X, y, g = [], [], []
    for r in rec_ids:
        for k, lab in enumerate(im.CLASSES):
            x = im.synthetic_recording(lab, seed=1000 * r + k)
            for w in im.windows(x, 100, 100):
                X.append(im.features(w)); y.append(lab); g.append(r)
    return np.array(X), np.array(y), np.array(g)


class TestImuSurface(unittest.TestCase):
    def test_to_array_and_missing_windows_dropped(self):
        s = [{"azL": 1.0, "azR": 1.0, "gxL": 0, "gxR": 0, "gyL": 0, "gyR": 0} for _ in range(10)]
        s[3]["azR"] = None
        x = im.to_array(s)
        self.assertTrue(np.isnan(x[3, 1]))
        self.assertEqual(len(im.windows(x, 5, 5)), 1)          # first window has the gap -> dropped
        with self.assertRaises(ValueError):
            im.windows(x, 0, 1)

    def test_features_finite_and_fixed_length(self):
        for lab in im.CLASSES:
            f = im.features(im.synthetic_recording(lab, seed=3)[:100])
            self.assertEqual(f.shape, (16,))
            self.assertTrue(np.isfinite(f).all())

    def test_confusion_and_accuracy(self):
        m = im.confusion(["bump", "smooth", "pothole"], ["bump", "pothole", "pothole"])
        self.assertEqual(m.sum(), 3)
        self.assertAlmostEqual(im.accuracy(m), 2 / 3)

    def test_pipeline_runs_with_recording_split(self):
        """Train/test split by synthetic recording id (no window of a test recording in training)."""
        Xtr, ytr, gtr = dataset(range(0, 20))
        Xte, yte, gte = dataset(range(20, 30))
        self.assertFalse(set(gtr) & set(gte))
        clf = im.GaussianNB().fit(Xtr, ytr)
        m = im.confusion(yte, clf.predict(Xte))
        self.assertEqual(m.sum(), len(yte))
        # Synthetic classes are easy by construction; this only checks the pipeline is wired correctly.
        self.assertGreater(im.accuracy(m), 1 / 3)


if __name__ == "__main__":
    unittest.main()
