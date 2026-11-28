"""Tracking behind the unified Detection interface (P4.1, A7 - quality limits still undefined).

`Tracker.update(dets, t)` takes the Detection list of one frame and returns the same detections with
`track_id` filled in (Detection is frozen, so copies are returned). Tracks never mix namespaces or labels
("hazard:pothole" never continues a "coco:person" track).

`IoUTracker` is the simple fallback chosen in P4.1: Ultralytics ByteTrack/BoT-SORT exist in the installed
ultralytics 8.4.192 (ultralytics/trackers/), but their matching needs the `lap` package, which is not
installed, and importing it triggers Ultralytics' automatic pip install (network) - not allowed unattended.
A ByteTrack adapter can be added later behind the same `Tracker` interface once `lap` is approved.

Parameters below are provisional engineering defaults, NOT accepted quality limits.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import List, Optional

from .types import Detection


def box_iou(a, b) -> float:
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


class Tracker:
    """Interface. Implementations assign track_id to each detection of a frame."""

    def update(self, dets: List[Detection], t: float) -> List[Detection]:
        raise NotImplementedError

    def reset(self) -> None:
        raise NotImplementedError


@dataclass
class _Track:
    tid: int
    label: str
    xyxy: tuple
    last_t: float
    last_frame: int
    hits: int = 1
    history: list = field(default_factory=list)   # (frame, t, xyxy)


class IoUTracker(Tracker):
    """Greedy IoU association per label.

    iou_min:   minimum IoU between a track's last box and a new detection to continue the track.
    max_age:   frames a track may be unmatched before it is dropped.
    min_hits:  detections needed before the id is reported (earlier frames get track_id None).
    """

    def __init__(self, iou_min: float = 0.3, max_age: int = 5, min_hits: int = 1):
        if not 0.0 < iou_min <= 1.0 or max_age < 0 or min_hits < 1:
            raise ValueError("bad tracker parameters")
        self.iou_min, self.max_age, self.min_hits = iou_min, max_age, min_hits
        self.reset()

    def reset(self) -> None:
        self.tracks: List[_Track] = []
        self.finished: List[_Track] = []
        self._next_id = 1
        self._frame = -1

    def update(self, dets: List[Detection], t: float) -> List[Detection]:
        self._frame += 1
        pairs = []
        for i, d in enumerate(dets):
            for k, tr in enumerate(self.tracks):
                if tr.label == d.label:
                    v = box_iou(tr.xyxy, d.xyxy)
                    if v >= self.iou_min:
                        pairs.append((v, d.conf, i, k))
        pairs.sort(key=lambda p: (-p[0], -p[1]))
        det_to_track: dict[int, _Track] = {}
        used_tracks = set()
        for v, _, i, k in pairs:
            if i in det_to_track or k in used_tracks:
                continue
            det_to_track[i] = self.tracks[k]
            used_tracks.add(k)
        out: List[Detection] = []
        for i, d in enumerate(dets):
            tr = det_to_track.get(i)
            if tr is None:
                tr = _Track(self._next_id, d.label, d.xyxy, t, self._frame)
                self._next_id += 1
                self.tracks.append(tr)
            else:
                tr.xyxy, tr.last_t, tr.last_frame, tr.hits = d.xyxy, t, self._frame, tr.hits + 1
            tr.history.append((self._frame, t, d.xyxy))
            out.append(replace(d, track_id=tr.tid if tr.hits >= self.min_hits else None))
        alive = []
        for tr in self.tracks:
            (alive if self._frame - tr.last_frame <= self.max_age else self.finished).append(tr)
        self.tracks = alive
        return out

    def all_tracks(self) -> List[_Track]:
        return self.finished + self.tracks


def make_tracker(cfg: Optional[dict] = None) -> Tracker:
    cfg = dict(cfg or {})
    kind = cfg.pop("type", "iou")
    if kind != "iou":
        raise ValueError(f"tracker type {kind!r} not available (only 'iou'; ByteTrack needs the 'lap' package)")
    return IoUTracker(**cfg)
