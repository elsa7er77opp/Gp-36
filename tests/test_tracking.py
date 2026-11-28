"""Tests for perception/tracking.py (P4.1). Synthetic boxes; no GPU or Ultralytics needed.
These check behaviour only; no tracking-quality limits are defined yet (A7 pending owner/supervisor)."""
import unittest

import helpers  # noqa: F401  (sets sys.path)

from perception.tracking import IoUTracker, Tracker, box_iou, make_tracker
from perception.types import Detection

W, H = 640, 480


def d(ns, name, x1, y1, x2, y2, conf=0.9, cls_id=0):
    return Detection(ns, cls_id, name, conf, (x1, y1, x2, y2), (W, H))


class TestTracker(unittest.TestCase):
    def test_interface(self):
        self.assertIsInstance(make_tracker(), Tracker)
        with self.assertRaises(ValueError):
            make_tracker({"type": "bytetrack"})
        with self.assertRaises(ValueError):
            IoUTracker(iou_min=0)

    def test_iou(self):
        self.assertAlmostEqual(box_iou((0, 0, 10, 10), (0, 0, 10, 10)), 1.0)
        self.assertAlmostEqual(box_iou((0, 0, 10, 10), (5, 0, 15, 10)), 50 / 150)
        self.assertEqual(box_iou((0, 0, 1, 1), (2, 2, 3, 3)), 0.0)

    def test_moving_object_keeps_id(self):
        tr = IoUTracker()
        ids = [tr.update([d("coco", "person", 100 + 5 * k, 100, 200 + 5 * k, 300)], k * 0.1)[0].track_id
               for k in range(20)]
        self.assertEqual(set(ids), {1})

    def test_two_objects_two_ids_and_labels_never_mix(self):
        tr = IoUTracker()
        out = tr.update([d("coco", "person", 100, 100, 200, 300), d("hazard", "pothole", 100, 100, 200, 300)], 0)
        self.assertEqual(len({o.track_id for o in out}), 2)
        out2 = tr.update([d("hazard", "pothole", 102, 100, 202, 300), d("coco", "person", 101, 100, 201, 300)], 0.1)
        by = {o.label: o.track_id for o in out2}
        self.assertEqual(by["coco:person"], out[0].track_id)
        self.assertEqual(by["hazard:pothole"], out[1].track_id)

    def test_gap_within_max_age_keeps_id_longer_gap_new_id(self):
        tr = IoUTracker(max_age=3)
        a = tr.update([d("coco", "car", 0, 0, 100, 100)], 0)[0].track_id
        for k in range(3):
            tr.update([], 0.1 * (k + 1))
        self.assertEqual(tr.update([d("coco", "car", 2, 0, 102, 100)], 0.4)[0].track_id, a)
        for k in range(5):
            tr.update([], 0.5 + 0.1 * k)
        self.assertNotEqual(tr.update([d("coco", "car", 2, 0, 102, 100)], 1.0)[0].track_id, a)

    def test_min_hits_hides_new_ids(self):
        tr = IoUTracker(min_hits=3)
        got = [tr.update([d("coco", "dog", 0, 0, 50, 50)], k)[0].track_id for k in range(4)]
        self.assertEqual(got, [None, None, 1, 1])

    def test_input_not_modified_and_reset(self):
        tr = IoUTracker()
        x = d("coco", "bus", 0, 0, 50, 50)
        tr.update([x], 0)
        self.assertIsNone(x.track_id)
        tr.reset()
        self.assertEqual(tr.update([x], 0)[0].track_id, 1)


if __name__ == "__main__":
    unittest.main()
