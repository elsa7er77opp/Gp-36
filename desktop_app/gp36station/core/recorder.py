"""Session recording: video (camera JPEG frames as received), detections, decisions, telemetry and events, together,
on the one session clock. Writes happen in a writer thread (sources are never blocked by disk I/O).

Folder  station_data/sessions/<YYYYmmdd-HHMMSS>_<name>/
  session.json     meta: status recording | complete | recovered, simulated flag, sources, worker info, notes
  video.mjpg       JPEG frames back to back (no re-encode)
  frames.csv       frame,t_rx,offset,size,w,h            (t_rx = session clock seconds, receive time)
  decisions.csv    frame,t_rx,t_result,latency_ms,state,shown_state,hazard_ms,coco_ms,worker_ms,reasons
  detections.csv   frame,t_rx,label,track_id,conf,x1,y1,x2,y2,frame_w,frame_h
  telemetry.csv    t_rx,source,channel,value,t_src       (value empty = missing)
  events.csv       t,source,text

A cut recording (killed process) keeps status "recording"; `recover_all` indexes what is complete and marks it
"recovered". Nothing is deleted.
"""
from __future__ import annotations

import csv
import io
import json
import os
import queue
import shutil
import threading
import time
from datetime import datetime
from pathlib import Path

MIN_FREE_GB = 15.0       # prompt: stop writing recordings below 15 GB free
MAX_TOTAL_GB = 3.5       # prompt: everything created < 4 GB


def free_gb(path: Path) -> float:
    return shutil.disk_usage(path).free / 1e9


def folder_gb(path: Path) -> float:
    total = 0
    for p in path.rglob("*"):
        try:
            if p.is_file():
                total += p.stat().st_size
        except OSError:
            pass
    return total / 1e9


def safe_name(s: str) -> str:
    keep = "".join(c if c.isalnum() or c in "-_" else "_" for c in s.strip())[:40]
    return keep or "session"


class Recorder:
    def __init__(self, sessions_dir: Path, clock, min_free_gb: float = MIN_FREE_GB, max_total_gb: float = MAX_TOTAL_GB):
        self.dir = Path(sessions_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.clock = clock
        self.min_free_gb, self.max_total_gb = min_free_gb, max_total_gb
        self.active: Path | None = None
        self.meta: dict = {}
        self._q: queue.Queue = queue.Queue(maxsize=5000)
        self._thread = None
        self.dropped = 0
        self.counts = {"frames": 0, "decisions": 0, "detections": 0, "telemetry": 0, "events": 0}
        self.stop_reason = ""
        self._used_gb_at_start = 0.0
        self._bytes = 0

    @property
    def recording(self) -> bool:
        return self.active is not None

    def can_record(self) -> tuple[bool, str]:
        f = free_gb(self.dir)
        if f < self.min_free_gb:
            return False, f"Only {f:.1f} GB free on the disk (needs {self.min_free_gb:.0f} GB)."
        used = folder_gb(self.dir)
        if used > self.max_total_gb:
            return False, f"Recordings already use {used:.2f} GB (limit {self.max_total_gb} GB)."
        return True, ""

    def start(self, name: str, meta: dict) -> Path:
        ok, why = self.can_record()
        if not ok:
            raise RuntimeError(why)
        self._used_gb_at_start = folder_gb(self.dir)
        self._bytes = 0
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        d = self.dir / f"{stamp}_{safe_name(name)}"
        d.mkdir(parents=False, exist_ok=False)
        self.meta = {"name": name, "created": datetime.now().isoformat(timespec="seconds"), "status": "recording",
                     "t_start": self.clock.now(), "clock": "session clock seconds since program start",
                     **meta}
        (d / "session.json").write_text(json.dumps(self.meta, indent=2), encoding="utf-8")
        self.counts = {k: 0 for k in self.counts}
        self.dropped = 0
        self.stop_reason = ""
        self.active = d
        self._q = queue.Queue(maxsize=5000)
        self._thread = threading.Thread(target=self._writer, args=(d, self._q), name="recorder", daemon=True)
        self._thread.start()
        return d

    def stop(self, reason: str = "stopped") -> Path | None:
        d = self.active
        if d is None:
            return None
        self.active = None
        self._q.put(("__end__", None))
        if self._thread:
            self._thread.join(timeout=10)
        self.meta.update(status="complete", t_end=self.clock.now(), stop_reason=reason, counts=self.counts,
                         dropped=self.dropped)
        self.meta["duration_s"] = round(self.meta["t_end"] - self.meta["t_start"], 3)
        (d / "session.json").write_text(json.dumps(self.meta, indent=2), encoding="utf-8")
        self.stop_reason = reason
        return d

    # ----- producers (any thread) -----
    def _put(self, item) -> None:
        if self.active is None:
            return
        try:
            self._q.put_nowait(item)
        except queue.Full:
            self.dropped += 1

    def frame(self, seq: int, jpeg: bytes, t_rx: float, w: int, h: int) -> None:
        self._put(("frame", (seq, jpeg, t_rx, w, h)))

    def decision(self, row: dict) -> None:
        self._put(("decision", row))

    def sample(self, smp) -> None:
        self._put(("tel", (smp.t_rx, smp.source, smp.channel, smp.value, smp.t_src)))

    def event(self, t: float, source: str, text: str) -> None:
        self._put(("event", (t, source, text)))

    # ----- writer thread -----
    def _writer(self, d: Path, q: queue.Queue) -> None:
        files = {
            "video": open(d / "video.mjpg", "ab"),
            "frames": open(d / "frames.csv", "a", newline="", encoding="utf-8"),
            "decisions": open(d / "decisions.csv", "a", newline="", encoding="utf-8"),
            "detections": open(d / "detections.csv", "a", newline="", encoding="utf-8"),
            "telemetry": open(d / "telemetry.csv", "a", newline="", encoding="utf-8"),
            "events": open(d / "events.csv", "a", newline="", encoding="utf-8"),
        }
        w = {k: csv.writer(f) for k, f in files.items() if k != "video"}
        w["frames"].writerow(["frame", "t_rx", "offset", "size", "w", "h"])
        w["decisions"].writerow(["frame", "t_rx", "t_result", "latency_ms", "state", "shown_state", "hazard_ms",
                                 "coco_ms", "worker_ms", "reasons"])
        w["detections"].writerow(["frame", "t_rx", "label", "track_id", "conf", "x1", "y1", "x2", "y2", "frame_w",
                                  "frame_h"])
        w["telemetry"].writerow(["t_rx", "source", "channel", "value", "t_src"])
        w["events"].writerow(["t", "source", "text"])
        offset = 0
        last_flush = time.monotonic()
        last_space = time.monotonic()
        try:
            while True:
                try:
                    kind, item = q.get(timeout=0.5)
                except queue.Empty:
                    kind, item = None, None
                if kind == "__end__":
                    break
                if kind == "frame":
                    seq, jpeg, t_rx, fw, fh = item
                    files["video"].write(jpeg)
                    w["frames"].writerow([seq, f"{t_rx:.6f}", offset, len(jpeg), fw, fh])
                    offset += len(jpeg)
                    self._bytes += len(jpeg)
                    self.counts["frames"] += 1
                elif kind == "decision":
                    r = item
                    w["decisions"].writerow([r["frame"], f"{r['t_rx']:.6f}", f"{r['t_result']:.6f}",
                                             f"{r['latency_ms']:.2f}", r["state"], r["shown_state"],
                                             f"{r['hazard_ms']:.2f}", f"{r['coco_ms']:.2f}", f"{r['worker_ms']:.2f}",
                                             " | ".join(r["reasons"])])
                    self.counts["decisions"] += 1
                    for dd in r["dets"]:
                        ns, _cid, name, conf, x1, y1, x2, y2, tid = dd
                        w["detections"].writerow([r["frame"], f"{r['t_rx']:.6f}", f"{ns}:{name}",
                                                  "" if tid is None else tid, f"{conf:.4f}", f"{x1:.1f}", f"{y1:.1f}",
                                                  f"{x2:.1f}", f"{y2:.1f}", *r["wh"]])
                        self.counts["detections"] += 1
                elif kind == "tel":
                    t_rx, src, ch, val, t_src = item
                    w["telemetry"].writerow([f"{t_rx:.6f}", src, ch, "" if val is None else f"{val:.6g}",
                                             "" if t_src is None else f"{t_src:.6f}"])
                    self.counts["telemetry"] += 1
                elif kind == "event":
                    t, src, text = item
                    w["events"].writerow([f"{t:.6f}", src, text])
                    self.counts["events"] += 1
                now = time.monotonic()
                if now - last_flush > 0.5:            # a killed process loses at most ~0.5 s
                    for f in files.values():
                        f.flush()
                    last_flush = now
                if now - last_space > 5.0:
                    last_space = now
                    if free_gb(d) < self.min_free_gb or self._used_gb_at_start + self._bytes / 1e9 > self.max_total_gb:
                        self.stop_reason = "disk limit"
                        threading.Thread(target=self.stop, args=("disk limit reached",), daemon=True).start()
        finally:
            for f in files.values():
                f.close()


# ----- reading and recovery -----
def read_frames_index(d: Path) -> list[dict]:
    """Rows of frames.csv whose bytes are really in video.mjpg (a cut file loses only the tail)."""
    out = []
    vid = d / "video.mjpg"
    size = vid.stat().st_size if vid.is_file() else 0
    for r in read_csv_rows(d / "frames.csv"):
        try:
            row = {"frame": int(r["frame"]), "t_rx": float(r["t_rx"]), "offset": int(r["offset"]),
                   "size": int(r["size"]), "w": int(r["w"]), "h": int(r["h"])}
        except (KeyError, TypeError, ValueError):
            break                                  # damaged line
        if row["offset"] + row["size"] > size:
            break                                  # the JPEG bytes of this frame never reached the disk
        out.append(row)
    return out


def read_jpeg(d: Path, row: dict) -> bytes:
    with open(d / "video.mjpg", "rb") as f:
        f.seek(row["offset"])
        return f.read(row["size"])


def read_csv_rows(path: Path) -> list[dict]:
    rows = []
    try:
        with open(path, newline="", encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        return rows
    if text and not text.endswith("\n"):
        text = text[:text.rfind("\n") + 1]        # a killed recording can end in half a line: drop it
    r = csv.reader(io.StringIO(text))
    head = next(r, None)
    if head is None:
        return rows
    for vals in r:
        if len(vals) != len(head):
            break                                  # damaged line: keep only what is complete before it
        rows.append(dict(zip(head, vals)))
    return rows


def load_meta(d: Path) -> dict | None:
    try:
        return json.loads((d / "session.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def save_meta(d: Path, meta: dict) -> None:
    tmp = d / "session.json.tmp"
    tmp.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    os.replace(tmp, d / "session.json")


def recover(d: Path) -> dict | None:
    """Make a cut recording usable: count what is complete, set status 'recovered'. Never deletes data."""
    meta = load_meta(d)
    if meta is None or meta.get("status") != "recording":
        return None
    frames = read_frames_index(d)
    tel = read_csv_rows(d / "telemetry.csv")
    ts = [f["t_rx"] for f in frames] + [float(r["t_rx"]) for r in tel[-1:]]
    t_end = max(ts) if ts else meta.get("t_start", 0.0)
    meta.update(status="recovered", t_end=t_end, duration_s=round(t_end - meta.get("t_start", t_end), 3),
                recovered_at=datetime.now().isoformat(timespec="seconds"),
                counts={"frames": len(frames), "telemetry": len(tel),
                        "decisions": len(read_csv_rows(d / "decisions.csv")),
                        "detections": len(read_csv_rows(d / "detections.csv")),
                        "events": len(read_csv_rows(d / "events.csv"))},
                stop_reason="program ended during recording (recovered)")
    save_meta(d, meta)
    return meta


def recover_all(sessions_dir: Path, active: Path | None = None) -> list[Path]:
    done = []
    if not Path(sessions_dir).is_dir():
        return done
    for d in sorted(Path(sessions_dir).iterdir()):
        if d.is_dir() and d != active and recover(d) is not None:
            done.append(d)
    return done


def list_sessions(sessions_dir: Path) -> list[dict]:
    out = []
    if not Path(sessions_dir).is_dir():
        return out
    for d in sorted(Path(sessions_dir).iterdir(), reverse=True):
        m = load_meta(d) if d.is_dir() else None
        if m is None:
            continue
        out.append({**m, "path": str(d), "folder": d.name})
    return out
