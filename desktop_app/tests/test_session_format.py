"""Phase 5 checks: session format, replay sync (video to telemetry within one frame), exports, crash recovery.

The sync test records frames whose picture encodes their own number (8 black/white blocks) and a telemetry channel
carrying the same number at the same receive time. Replay must show, at any time t, the frame whose number equals
the newest telemetry value at or before t - i.e. picture and data agree to the frame."""
import csv
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

from gp36station.core import recorder as rec
from gp36station.core.bus import Sample, SessionClock
from gp36station.ui import items

APP = Path(__file__).resolve().parents[1]
W, H, BITS = 320, 240, 10


def frame_jpeg(n: int) -> bytes:
    img = np.full((H, W, 3), 128, np.uint8)
    bw = W // BITS
    for b in range(BITS):
        img[60:180, b * bw:(b + 1) * bw] = 255 if (n >> b) & 1 else 0
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 80])
    assert ok
    return buf.tobytes()


def decode_n(bgr) -> int:
    bw = W // BITS
    return sum((1 << b) for b in range(BITS) if bgr[120, b * bw + bw // 2].mean() > 128)


class FakeClock:
    def __init__(self):
        self.t = 100.0

    def now(self):
        return self.t


def record_synthetic(sessions: Path, n_frames=120, fps=15.0, tel_hz=50.0):
    clock = FakeClock()
    r = rec.Recorder(sessions, clock)
    d = r.start("sync test", {"simulated": True, "sources": ["SIMULATED synthetic"]})
    t0 = clock.t
    tel_t = t0
    for i in range(1, n_frames + 1):
        t = t0 + i / fps
        while tel_t + 1 / tel_hz < t:            # other telemetry in between frames (noise channel)
            tel_t += 1 / tel_hz
            r.sample(Sample("serial", "serial.us_l", 50.0 + i % 7, tel_t, None))
        clock.t = t
        r.frame(i, frame_jpeg(i), t, W, H)
        r.sample(Sample("test", "test.frame_no", float(i), t, None))
        r.decision({"frame": i, "t_rx": t, "t_result": t + 0.12, "latency_ms": 120.0,
                    "state": "SAFE" if i % 30 < 20 else "STOP", "shown_state": "SAFE" if i % 30 < 20 else "STOP",
                    "hazard_ms": 80.0, "coco_ms": 30.0, "worker_ms": 115.0, "reasons": [],
                    "dets": [("coco", 5, "bus", 0.8, 10.0, 20.0, 100.0, 120.0, 3)] if i % 2 else [],
                    "wh": [W, H]})
    clock.t += 0.1
    r.event(clock.t, "test", "end")
    out = r.stop("test done")
    return out, t0, n_frames, fps


class Capture:
    """Stands in for the replay VideoItem."""
    def __init__(self):
        self.frame = None

    def push(self, frame=None, **kw):
        if frame is not None:
            self.frame = frame

    def clear(self):
        self.frame = None


@pytest.fixture
def sessions_ctl(qapp, tmp_path):
    from gp36station.ui.pages import SessionsCtl
    st = SimpleNamespace(recorder=rec.Recorder(tmp_path / "sessions", SessionClock()), data_dir=tmp_path,
                         recovered=[])
    b = SimpleNamespace(toast=SimpleNamespace(emit=lambda m: None), openPath=lambda p: None)
    cap = Capture()
    items.FEEDS.setdefault("replay", []).append(cap)
    c = SessionsCtl(b, st)
    yield c, cap, tmp_path / "sessions"
    items.FEEDS["replay"].remove(cap)


def test_session_files_and_meta(tmp_path):
    d, t0, n, fps = record_synthetic(tmp_path / "sessions")
    for name in ("video.mjpg", "frames.csv", "decisions.csv", "detections.csv", "telemetry.csv", "events.csv",
                 "session.json"):
        assert (d / name).is_file(), name
    m = rec.load_meta(d)
    assert m["status"] == "complete" and m["simulated"] is True
    assert m["counts"]["frames"] == n and m["counts"]["decisions"] == n and m["dropped"] == 0
    frames = rec.read_frames_index(d)
    assert [f["frame"] for f in frames] == list(range(1, n + 1))
    for f in frames[::17]:
        bgr = cv2.imdecode(np.frombuffer(rec.read_jpeg(d, f), np.uint8), cv2.IMREAD_COLOR)
        assert decode_n(bgr) == f["frame"]
    assert len(rec.read_csv_rows(d / "detections.csv")) == (n + 1) // 2


def test_replay_in_sync_within_one_frame(sessions_ctl):
    ctl, cap, sessions = sessions_ctl
    d, t0, n, fps = record_synthetic(sessions)
    ctl.refresh()
    assert ctl.sessions and ctl.sessions[0]["simulated"]
    ctl.select(str(d))
    tel = ctl.src.tel["test.frame_no"]
    tel_t = [t for t, _ in tel]
    rng = np.random.default_rng(1)
    checks = 0
    worst = 0
    # exact frame times are checked too (+1 us: times are stored with 6 decimals)
    for t in np.concatenate([rng.uniform(t0 + 1 / fps + 1e-6, t0 + n / fps, 300), [t0 + k / fps + 1e-6 for k in range(1, n + 1)]]):
        ctl.seek(float(t))
        shown = decode_n(cap.frame.bgr)                      # what the picture shows
        import bisect
        k = bisect.bisect_right(tel_t, float(t)) - 1
        data_no = int(tel[k][1])                             # what the telemetry says at the cursor
        worst = max(worst, abs(shown - data_no))
        checks += 1
    assert worst == 0, f"picture and telemetry differ by up to {worst} frames"
    assert checks == 300 + n
    # stepping goes one frame at a time
    ctl.seek(t0 + 10 / fps)
    a = decode_n(cap.frame.bgr)
    ctl.stepFrame(1)
    assert decode_n(cap.frame.bgr) == a + 1
    ctl.stepFrame(-1)
    assert decode_n(cap.frame.bgr) == a


def test_exports_open(sessions_ctl):
    from gp36station.ui import pages as pg
    ctl, cap, sessions = sessions_ctl
    d, t0, n, fps = record_synthetic(sessions)
    ctl.select(str(d))
    out = d / "exports"
    out.mkdir()
    c = Path(pg.export_csv(d, out, ctl.meta))
    rows = list(csv.reader(c.open(encoding="utf-8")))
    assert "SIMULATED" in " ".join(rows[0])
    assert rows[1][:5] == ["frame", "t_rx", "t_result", "latency_ms", "state"]
    assert len(rows) == 2 + n
    # each decision row carries the frame number channel value of its own frame (decision time = receive + 0.12 s,
    # so the newest frame_no sample at that time is this frame or a later one)
    i = rows[1].index("test.frame_no")
    for r in rows[2:]:
        assert int(float(r[i])) >= int(r[0])
    m = Path(pg.export_mp4(d, out, ctl.meta, ctl.frames, ctl.dets, ctl.decisions))
    cap_v = cv2.VideoCapture(str(m))
    assert cap_v.isOpened()
    got = 0
    while True:
        ok, img = cap_v.read()
        if not ok:
            break
        got += 1
    cap_v.release()
    assert got == n
    p = Path(pg.export_pdf(d, out, ctl.meta, ctl.frames, ctl.decisions, ctl.src.tel, ctl.t0, ctl.t1))
    b = p.read_bytes()
    assert b.startswith(b"%PDF") and b"%%EOF" in b[-64:] and len(b) > 2000


KILL_SCRIPT = r'''
import sys, time
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from gp36station.core import recorder as rec
from gp36station.core.bus import Sample, SessionClock
sys.path.insert(0, sys.argv[3])
from test_session_format import frame_jpeg, W, H
clock = SessionClock()
r = rec.Recorder(Path(sys.argv[2]), clock)
d = r.start("killed", {"simulated": True})
print(d, flush=True)
i = 0
while True:
    i += 1
    t = clock.now()
    r.frame(i, frame_jpeg(i), t, W, H)
    r.sample(Sample("test", "test.frame_no", float(i), t, None))
    time.sleep(0.02)
'''


def test_killed_recording_is_recovered(tmp_path):
    sessions = tmp_path / "sessions"
    p = subprocess.Popen([sys.executable, "-c", KILL_SCRIPT, str(APP), str(sessions), str(APP / "tests")],
                         stdout=subprocess.PIPE, text=True)
    d = Path(p.stdout.readline().strip())
    time.sleep(2.5)
    p.kill()                                   # hard kill: no stop(), no flush
    p.wait(10)
    p.stdout.close()
    assert rec.load_meta(d)["status"] == "recording"
    with open(d / "telemetry.csv", "a", encoding="utf-8") as f:
        f.write("12.3456,test,test.fra")       # a half-written line, as a kill can leave
    got = rec.recover_all(sessions)
    assert got == [d]
    m = rec.load_meta(d)
    assert m["status"] == "recovered" and m["counts"]["frames"] > 20
    frames = rec.read_frames_index(d)
    assert len(frames) == m["counts"]["frames"]
    for f in frames:                           # every indexed frame is complete and decodes to its own number
        bgr = cv2.imdecode(np.frombuffer(rec.read_jpeg(d, f), np.uint8), cv2.IMREAD_COLOR)
        assert bgr is not None and decode_n(bgr) == f["frame"]
    tel = rec.read_csv_rows(d / "telemetry.csv")
    assert all(r["channel"] == "test.frame_no" for r in tel)
    assert rec.recover_all(sessions) == []    # recovering twice changes nothing
