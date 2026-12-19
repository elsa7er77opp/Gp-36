"""Controllers for the Sensors export, Guided tests, Sessions (library, replay, exports), Evidence and System pages."""
from __future__ import annotations

import bisect
import csv
import json
import re
import shutil
import threading
import time
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from ..core import benchtests as bt
from ..core import recorder as rec
from ..core.station import pct
from . import items
from .plotdraw import PRINT_COLORS, plot_to_png
from .report import Page

ALLOWED_STATUS = ["unverified", "implemented", "simulated", "tested", "blocked"]   # never "passed" (prompt)


def mark_for(simulated: bool, replay: bool = False) -> str:
    parts = []
    if replay:
        parts.append("REPLAY")
    if simulated:
        parts.append("SIMULATED - demo sources, not a hardware result")
    return " / ".join(parts)


def f(v, nd=2):
    return "-" if v is None else f"{v:.{nd}f}"


# =====================================================================================================================
class TestsCtl(QObject):
    changed = Signal()

    def __init__(self, backend, st):
        super().__init__()
        self.b, self.st = backend, st
        self.run: bt.TestRun | None = None
        self.i = 0
        self._sampling_until = None
        self._sample_t0 = None
        self._enc_start = {}
        self.message = ""
        self.saved = []
        self._live = ""
        self._timer = QTimer(self)
        self._timer.setInterval(100)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _source(self):
        r = self.st.bus.read("serial.us_l")
        return "serial" if r is not None and not r.stale else "hub"

    @Slot(str, "QVariantMap")
    def begin(self, kind, opts):
        opts = dict(opts or {})
        src = opts.get("source") or self._source()
        sim = self.st.bus.is_simulated()
        if kind == "tape":
            lim = opts.get("limit")
            lim = bt.A4_LIMIT_CM if lim in (None, "") else float(lim)
            self.run = bt.TestRun("tape", "HC-SR04 tape check", bt.tape_steps("serial" if src == "serial" else "hub"),
                                  simulated=sim, limits={"abs_error_cm": lim})
        elif kind == "zero":
            imus = ["68", "69"] if src == "serial" else ["L", "R"]
            self.run = bt.TestRun("zero", "MPU6050 zero offset", [
                bt.Step(f"imu{a}", f"Lay IMU {a} flat on the bench, chip side up, and do not touch it. Press Sample.",
                        f"imu.{a}", None) for a in imus], simulated=sim,
                limits={k: (None if opts.get(f"lim_{k}") in (None, "") else float(opts[f"lim_{k}"]))
                        for k in ("ax", "ay", "az", "gx", "gy", "gz")})
        elif kind == "tilt":
            a = "68" if src == "serial" else "L"
            refs = [float(x) for x in str(opts.get("angles") or "0, 10, 20").replace(";", ",").split(",") if x.strip()]
            self.run = bt.TestRun("tilt", "MPU6050 tilt check", [
                bt.Step(f"tilt_{r:g}", f"Tilt IMU {a} to {r:g} deg about its Y axis (pitch), measured with your "
                        f"protractor or wedge. Keep still, press Sample.", f"imu.{a}", r) for r in refs],
                simulated=sim, limits={"abs_error_deg": None if opts.get("limit") in (None, "") else float(opts["limit"])})
        elif kind == "encoder":
            turns = float(opts.get("turns") or 5)
            exp = opts.get("expected")
            exp = 20.0 if exp in (None, "") else float(exp)
            pre = "serial" if src == "serial" else "hub"
            self.run = bt.TestRun("encoder", "Encoder counts per turn", [
                bt.Step(f"enc_{s}", f"Mark the {n} wheel. Press Start, turn it exactly {turns:g} full turns by hand, "
                        f"then press Stop.", f"{pre}.enc_{s}", turns) for s, n in (("l", "LEFT"), ("r", "RIGHT"))],
                simulated=sim, limits={"expected": exp, "error_counts": None if opts.get("limit") in (None, "")
                                       else float(opts["limit"])})
        else:
            return
        self.i = 0
        self.saved = []
        self.message = "Data source: " + ("sensor board (serial)" if src == "serial" else "hub (UDP)") + \
            (" - SIMULATED" if sim else "")
        self.changed.emit()

    @Slot()
    def sample(self):
        if self.run is None or self.i >= len(self.run.steps) or self._sampling_until is not None:
            return
        step = self.run.steps[self.i]
        now = self.st.clock.now()
        if self.run.kind == "encoder":
            if step.key in self._enc_start:          # second press = stop
                r = self.st.bus.read(step.channel)
                start = self._enc_start.pop(step.key)
                end = None if r is None else r.value
                self.run.samples[step.key] = [(start[0], start[1]), (now, end)]
                lim = self.run.limits
                self.run.results[step.key] = bt.encoder_result(
                    None if start[1] is None else int(start[1]), None if end is None else int(end), step.ref,
                    lim["expected"], lim["error_counts"])
                self.i += 1
            else:
                r = self.st.bus.read(step.channel)
                self._enc_start[step.key] = (now, None if r is None else r.value)
            self.changed.emit()
            return
        self._sample_t0 = now
        self._sampling_until = now + step.seconds
        self.changed.emit()

    @Slot()
    def skip(self):
        if self.run and self.i < len(self.run.steps):
            self.i += 1
            self.changed.emit()

    @Slot()
    def reset(self):
        self.run = None
        self._sampling_until = None
        self._enc_start = {}
        self.changed.emit()

    def _tick(self):
        run = self.run
        if run is None or self.i >= len(run.steps):
            if self._live:
                self._live = ""
                self.changed.emit()
            return
        step = run.steps[self.i]
        if run.kind in ("zero", "tilt"):
            vals = [self.st.bus.read(f"{step.channel}.{k}") for k in ("ax", "ay", "az")]
            if all(v is not None and v.value is not None for v in vals):
                if run.kind == "tilt":
                    p, r = bt.tilt_deg(*(v.value for v in vals))
                    live = f"pitch {p:+.1f} deg   roll {r:+.1f} deg"
                else:
                    live = f"a {vals[0].value:+.2f} {vals[1].value:+.2f} {vals[2].value:+.2f} g"
            else:
                live = "no data from this IMU"
        else:
            r = self.st.bus.read(step.channel)
            live = "no data" if r is None else ("missing (no echo)" if r.value is None else
                                                 f"{r.value:.1f} {'cm' if run.kind == 'tape' else 'counts'}")
        now = self.st.clock.now()
        if self._sampling_until is not None and now >= self._sampling_until:
            t0, t1 = self._sample_t0, self._sampling_until
            self._sampling_until = None
            if run.kind == "tape":
                pts = self.st.bus.history(step.channel, t0, t1)
                run.samples[step.key] = pts
                run.results[step.key] = bt.tape_result([v for _, v in pts], step.ref, run.limits["abs_error_cm"])
            elif run.kind == "zero":
                d = {k: [v for _, v in self.st.bus.history(f"{step.channel}.{k}", t0, t1)]
                     for k in ("ax", "ay", "az", "gx", "gy", "gz")}
                for k, v in d.items():
                    run.samples[f"{step.key}.{k}"] = list(zip([t for t, _ in self.st.bus.history(
                        f"{step.channel}.{k}", t0, t1)], v))
                run.results[step.key] = bt.zero_offset_result(d, run.limits)
            elif run.kind == "tilt":
                h = {k: self.st.bus.history(f"{step.channel}.{k}", t0, t1) for k in ("ax", "ay", "az")}
                n = min(len(h["ax"]), len(h["ay"]), len(h["az"]))
                res = bt.tilt_result([p[1] for p in h["ax"][:n]], [p[1] for p in h["ay"][:n]],
                                     [p[1] for p in h["az"][:n]], step.ref, "pitch", run.limits["abs_error_deg"])
                run.samples[step.key] = [(h["ax"][j][0], None if None in (h["ax"][j][1], h["ay"][j][1], h["az"][j][1])
                                          else bt.tilt_deg(h["ax"][j][1], h["ay"][j][1], h["az"][j][1])[0])
                                         for j in range(n)]
                run.results[step.key] = res
            self.i += 1
        self._live = live
        self.changed.emit()

    # ----- QML view -----
    def _get_view(self):
        run = self.run
        if run is None:
            return {"active": False}
        steps = []
        for k, s in enumerate(run.steps):
            res = run.results.get(s.key)
            steps.append({"key": s.key, "text": s.text, "state": "done" if res else ("now" if k == self.i else "todo"),
                          "summary": self._summary(run.kind, res)})
        now = self.st.clock.now()
        prog = 0.0
        if self._sampling_until is not None:
            prog = min(1.0, (now - self._sample_t0) / max(0.01, self._sampling_until - self._sample_t0))
        cur = run.steps[self.i] if self.i < len(run.steps) else None
        return {"active": True, "kind": run.kind, "title": run.title, "steps": steps, "index": self.i,
                "done": self.i >= len(run.steps), "text": cur.text if cur else "All steps done. Save the result.",
                "sampling": self._sampling_until is not None, "progress": prog, "live": self._live,
                "encRunning": bool(cur and cur.key in self._enc_start), "message": self.message,
                "rows": self._rows(), "header": self._header(), "saved": self.saved, "simulated": run.simulated}

    view = Property("QVariantMap", _get_view, notify=changed)

    @staticmethod
    def _summary(kind, r):
        if not r:
            return ""
        if kind == "tape":
            w = "" if r["within_limit"] is None else ("  within limit" if r["within_limit"] else "  OUTSIDE limit")
            return f"mean {f(r['mean'], 1)} cm  error {f(r['error'], 1)} cm  sd {f(r['sd'], 2)}  n {r['n']}{w}"
        if kind == "zero":
            return "offsets " + " ".join(f"{k} {f(r[k]['offset'], 3)}" for k in ("ax", "ay", "az", "gx", "gy", "gz"))
        if kind == "tilt":
            return f"mean {f(r['mean'], 1)} deg  error {f(r['error'], 1)} deg  sd {f(r['sd'], 2)}  n {r['n']}"
        if kind == "encoder":
            return f"counts {r['delta']}  per turn {f(r['per_turn'], 2)}  error {f(r['error'], 2)}"
        return ""

    def _header(self):
        k = self.run.kind if self.run else ""
        return {"tape": ["step", "ref cm", "mean cm", "sd cm", "range cm", "error cm", "abs err", "n", "missing",
                         "limit", "within"],
                "zero": ["imu", "axis", "expected", "mean", "offset", "sd", "n", "missing", "limit", "within"],
                "tilt": ["step", "ref deg", "mean deg", "sd deg", "error deg", "n", "missing", "limit", "within"],
                "encoder": ["wheel", "turns", "counts", "per turn", "expected", "error", "limit", "within"]}.get(k, [])

    def _rows(self):
        run = self.run
        out = []
        if run is None:
            return out
        yn = (lambda w: "" if w is None else ("yes" if w else "NO"))
        for s in run.steps:
            r = run.results.get(s.key)
            if not r:
                continue
            if run.kind == "tape":
                out.append([s.key, f(r["ref"], 0), f(r["mean"]), f(r["sd"]), f(r["range"]), f(r["error"]),
                            f(r["abs_error"]), r["n"], r["missing"], f(r["limit"], 1), yn(r["within_limit"])])
            elif run.kind == "zero":
                for k in ("ax", "ay", "az", "gx", "gy", "gz"):
                    x = r[k]
                    out.append([s.key, k, f(x["expected"], 2), f(x["mean"], 4), f(x["offset"], 4), f(x["sd"], 4),
                                x["n"], x["missing"], f(x["limit"], 3), yn(x["within_limit"])])
            elif run.kind == "tilt":
                out.append([s.key, f(r["ref"], 1), f(r["mean"]), f(r["sd"]), f(r["error"]), r["n"], r["missing"],
                            f(r["limit"], 1), yn(r["within_limit"])])
            elif run.kind == "encoder":
                out.append([s.key, f(r["turns"], 1), r["delta"] if r["delta"] is not None else "-", f(r["per_turn"]),
                            f(r["expected"], 1), f(r["error"]), f(r["limit"], 1), yn(r["within_limit"])])
        return out

    @Slot(result=str)
    def save(self):
        run = self.run
        if run is None or not run.results:
            self.b.toast.emit("Nothing measured yet")
            return ""
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        d = self.st.data_dir / "tests" / f"{stamp}_{run.kind}{'_SIMULATED' if run.simulated else ''}"
        d.mkdir(parents=True, exist_ok=False)
        header, rows = self._header(), self._rows()
        bt.write_csv(d / f"{run.kind}_{stamp}.csv", run, rows, header)
        series = [(k, v) for k, v in run.samples.items() if "." not in k or k.endswith(".az") or k.endswith(".gz")]
        ts = [t for _, pts in series for t, _ in pts]
        png = d / f"{run.kind}_{stamp}.png"
        mark = mark_for(run.simulated)
        if ts:
            t0 = min(ts)
            rel = [(k, [(t - t0, v) for t, v in pts]) for k, pts in series]
            unit = {"tape": "cm", "zero": "g / deg/s", "tilt": "deg", "encoder": "counts"}[run.kind]
            plot_to_png(str(png), [(k, c, pts) for (k, pts), c in zip(rel, _cycle())], 0.0,
                        max(1.0, max(ts) - t0), PRINT_COLORS, run.title, unit, mark=mark)
        pdf = d / f"{run.kind}_{stamp}.pdf"
        pg = Page(pdf, run.title, mark)
        pg.text(f"Started {run.started}. Data source: {self.message}.", 9)
        pg.text("Definitions: mean of valid samples; spread = sample standard deviation (n-1); error = mean - "
                "reference; missing samples (no echo, '--') are counted and never averaged in.", 8.5,
                color=__import__("PySide6.QtGui", fromlist=["QColor"]).QColor("#50565C"))
        if run.kind == "tape":
            pg.text(f"Limit: |error| <= {f(run.limits['abs_error_cm'], 1)} cm (PROJECT_PLAN.md A4). 'within' is a "
                    "check of this table only; the A4 status is set by Ahmed on the Evidence page.", 8.5)
        widths = None
        pg.table(header, rows, widths, size=7.5 if len(header) > 9 else 8.5)
        if ts:
            t0 = min(ts)
            pg.plot([(k, [(t - t0, v) for t, v in pts]) for k, pts in series][:6], 0.0, max(1.0, max(ts) - t0),
                    "Samples (time from first sample)", "")
        pg.finish(f"Files: {d.name}. CSV holds every raw sample.")
        self.saved = [str(d / f"{run.kind}_{stamp}.csv"), str(png), str(pdf)]
        self.b.toast.emit(f"Saved {d.name}")
        self.changed.emit()
        return str(d)


def _cycle():
    from .plotdraw import SERIES_LIGHT
    i = 0
    while True:
        yield SERIES_LIGHT[i % len(SERIES_LIGHT)]
        i += 1


# =====================================================================================================================
class ReplaySource:
    """Telemetry of a recorded session for PlotItems (source 'replay')."""

    def __init__(self):
        self.tel: dict = {}
        self.t = 0.0

    def now(self):
        return self.t

    def history(self, ch, t0, t1):
        pts = self.tel.get(ch, [])
        a = bisect.bisect_left(pts, t0, key=lambda p: p[0])
        b = bisect.bisect_right(pts, t1, key=lambda p: p[0])
        return pts[a:b]


class SessionsCtl(QObject):
    changed = Signal()
    replayChanged = Signal()
    exportDone = Signal(str)

    def __init__(self, backend, st):
        super().__init__()
        self.b, self.st = backend, st
        self._list = []
        self._filter = ""
        self.sel = None
        self.meta = {}
        self.frames = []
        self.frame_t = []
        self.decisions = {}
        self.dets = {}
        self.events = []
        self.src = ReplaySource()
        items.PLOT_SOURCES["replay"] = self.src
        self.t = 0.0
        self.t0 = self.t1 = 0.0
        self.playing = False
        self.busy = ""
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._play_tick)
        self._last_wall = None
        self._shown_i = -1
        self.recovered_msg = ""
        if st.recovered:
            self.recovered_msg = (f"Recovered {len(st.recovered)} recording(s) cut by a crash: " +
                                  ", ".join(p.name for p in st.recovered))
        self.refresh()

    @Slot()
    def refresh(self):
        self._list = rec.list_sessions(self.st.data_dir / "sessions")
        self.changed.emit()

    @Slot(str)
    def setFilter(self, s):
        self._filter = s.lower().strip()
        self.changed.emit()

    def _get_list(self):
        out = []
        for m in self._list:
            text = (m.get("name", "") + " " + m.get("notes", "") + " " + m.get("folder", "")).lower()
            if self._filter and self._filter not in text:
                continue
            c = m.get("counts") or {}
            out.append({"path": m["path"], "folder": m["folder"], "name": m.get("name", ""),
                        "created": m.get("created", ""), "status": m.get("status", ""),
                        "duration": m.get("duration_s"), "frames": c.get("frames"), "notes": m.get("notes", ""),
                        "simulated": bool(m.get("simulated")), "thumb": "image://thumb/" + m["folder"]})
        return out

    sessions = Property("QVariantList", _get_list, notify=changed)

    def _get_rmsg(self):
        return self.recovered_msg

    recoveredMsg = Property(str, _get_rmsg, notify=changed)

    @Slot(str)
    def select(self, path):
        d = Path(path)
        if self.st.recorder.active and d == self.st.recorder.active:
            self.b.toast.emit("This session is still recording")
            return
        self.pause()
        self.sel = d
        self.meta = rec.load_meta(d) or {}
        self.frames = rec.read_frames_index(d)
        self.frame_t = [r["t_rx"] for r in self.frames]
        self.decisions = {}
        for r in rec.read_csv_rows(d / "decisions.csv"):
            self.decisions[int(r["frame"])] = r
        self.dets = {}
        for r in rec.read_csv_rows(d / "detections.csv"):
            ns, name = r["label"].split(":", 1)
            self.dets.setdefault(int(r["frame"]), []).append(
                (ns, 0, name, float(r["conf"]), float(r["x1"]), float(r["y1"]), float(r["x2"]), float(r["y2"]),
                 int(r["track_id"]) if r["track_id"] else None))
        tel = {}
        for r in rec.read_csv_rows(d / "telemetry.csv"):
            tel.setdefault(r["channel"], []).append((float(r["t_rx"]), float(r["value"]) if r["value"] else None))
        self.src.tel = tel
        self.events = [(float(r["t"]), r["source"], r["text"]) for r in rec.read_csv_rows(d / "events.csv")]
        ts = self.frame_t + [p[0] for pts in tel.values() for p in pts[:1] + pts[-1:]]
        self.t0 = min(ts) if ts else self.meta.get("t_start", 0.0)
        self.t1 = max(ts) if ts else self.t0 + 1
        self.src.origin = self.t0                  # replay plots count seconds from the session start
        self._shown_i = -1
        self.seek(self.t0)
        self.replayChanged.emit()

    def frame_index_at(self, t: float) -> int:
        """Last frame received at or before t (what the live screen showed at time t)."""
        return bisect.bisect_right(self.frame_t, t) - 1

    @Slot(float)
    def seek(self, t):
        self.t = max(self.t0, min(self.t1, t))
        self.src.t = self.t
        i = self.frame_index_at(self.t)
        if i != self._shown_i:
            self._shown_i = i
            self._show(i)
        self.replayChanged.emit()

    def _show(self, i):
        sim = bool(self.meta.get("simulated"))
        mark = mark_for(sim, True).split(" - ")[0] if sim else "REPLAY"
        if i < 0:
            for it in items.feed_items("replay"):
                it.push(mark=mark)
                it.clear()
            return
        row = self.frames[i]
        import cv2
        import numpy as np
        jpg = rec.read_jpeg(self.sel, row)
        bgr = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)

        class Fr:
            pass
        fr = Fr()
        fr.bgr, fr.t_rx, fr.seq, fr.w, fr.h = bgr, row["t_rx"], row["frame"], row["w"], row["h"]
        res = {"dets": self._dets_for(row["frame"]), "wh": [row["w"], row["h"]]}
        for it in items.feed_items("replay"):
            it.push(frame=fr, result=res, mark=mark, now_fn=lambda: self.t)

    def _dets_for(self, frame_no):
        """Detections of the newest decision whose frame is <= this frame (as on the live screen)."""
        if frame_no in self.dets:
            return self.dets[frame_no]
        keys = [k for k in self.decisions if k <= frame_no]
        k = max(keys) if keys else None
        return self.dets.get(k, []) if k is not None else []

    def _state_at(self, t):
        best = None
        for k, r in self.decisions.items():
            tr = float(r["t_result"])
            if tr <= t and (best is None or tr > float(best["t_result"])):
                best = r
        return best

    @Slot()
    def play(self):
        if self.sel is None:
            return
        if self.t >= self.t1:
            self.seek(self.t0)
        self.playing = True
        self._last_wall = time.monotonic()
        self._timer.start()
        self.replayChanged.emit()

    @Slot()
    def pause(self):
        self.playing = False
        self._timer.stop()
        self.replayChanged.emit()

    @Slot(int)
    def stepFrame(self, d):
        if not self.frames:
            return
        i = max(0, min(len(self.frames) - 1, self.frame_index_at(self.t) + d))
        self.seek(self.frames[i]["t_rx"])

    def _play_tick(self):
        now = time.monotonic()
        dt = now - (self._last_wall or now)
        self._last_wall = now
        self.seek(self.t + dt)
        if self.t >= self.t1:
            self.pause()

    def _get_replay(self):
        if self.sel is None:
            return {"loaded": False}
        d = self._state_at(self.t)
        i = self.frame_index_at(self.t)
        return {"loaded": True, "folder": self.sel.name, "name": self.meta.get("name", ""), "t": self.t - self.t0,
                "t0": self.t0, "t1": self.t1, "tAbs": self.t, "dur": self.t1 - self.t0, "playing": self.playing,
                "frame": self.frames[i]["frame"] if i >= 0 else -1, "index": i, "nFrames": len(self.frames),
                "t0Abs": self.t0,
                "frameT": (self.frames[i]["t_rx"] - self.t0) if i >= 0 else None,
                "state": d["shown_state"] if d else "-", "reasons": d["reasons"] if d else "",
                "simulated": bool(self.meta.get("simulated")), "status": self.meta.get("status", ""),
                "notes": self.meta.get("notes", ""), "busy": self.busy,
                "events": [{"t": t - self.t0, "text": f"{s}: {x}"} for t, s, x in self.events
                           if "STOP" in x or "RESUME" in x or s in ("operator", "worker")][:200],
                "decisions": [{"t": float(r["t_result"]) - self.t0, "s": r["shown_state"]}
                              for r in list(self.decisions.values())[::max(1, len(self.decisions) // 600)]]}

    replay = Property("QVariantMap", _get_replay, notify=replayChanged)

    @Slot(str)
    def setNotes(self, text):
        if self.sel is None:
            return
        m = rec.load_meta(self.sel) or {}
        m["notes"] = text
        rec.save_meta(self.sel, m)
        self.meta = m
        self.refresh()

    # ----- exports (threads) -----
    def _export_dir(self):
        d = self.sel / "exports"
        d.mkdir(exist_ok=True)
        return d

    def _run_export(self, name, fn):
        if self.sel is None or self.busy:
            return
        self.busy = name
        self.replayChanged.emit()

        def run():
            try:
                p = fn()
                msg = f"Exported {Path(p).name}"
            except Exception as e:
                p, msg = "", f"Export failed: {e}"
            self.busy = ""
            self.b.toast.emit(msg)
            self.exportDone.emit(str(p))
            self.replayChanged.emit()
        threading.Thread(target=run, daemon=True).start()

    @Slot()
    def exportCsv(self):
        self._run_export("CSV", lambda: export_csv(self.sel, self._export_dir(), self.meta))

    @Slot()
    def exportMp4(self):
        self._run_export("MP4", lambda: export_mp4(self.sel, self._export_dir(), self.meta, self.frames, self.dets,
                                                   self.decisions))

    @Slot()
    def exportPdf(self):
        self._run_export("PDF", lambda: export_pdf(self.sel, self._export_dir(), self.meta, self.frames, self.decisions,
                                                   self.src.tel, self.t0, self.t1))

    @Slot()
    def openFolder(self):
        if self.sel is not None:
            self.b.openPath(str(self.sel))


def export_csv(d: Path, out: Path, meta: dict) -> str:
    """One wide CSV: decisions joined with the newest telemetry value of each channel (with its age)."""
    tel = {}
    for r in rec.read_csv_rows(d / "telemetry.csv"):
        tel.setdefault(r["channel"], []).append((float(r["t_rx"]), r["value"]))
    chans = sorted(tel)
    p = out / f"{d.name}_decisions_telemetry.csv"
    sim = "SIMULATED" if meta.get("simulated") else "live"
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow([f"# GP36 Station export of {d.name}", f"data: {sim}", "times = session clock s (receive time)"])
        w.writerow(["frame", "t_rx", "t_result", "latency_ms", "state", "shown_state", "reasons"] +
                   [x for c in chans for x in (c, c + "_age_s")])
        idx = {c: 0 for c in chans}
        for r in rec.read_csv_rows(d / "decisions.csv"):
            t = float(r["t_result"])
            row = [r["frame"], r["t_rx"], r["t_result"], r["latency_ms"], r["state"], r["shown_state"], r["reasons"]]
            for c in chans:
                pts = tel[c]
                while idx[c] + 1 < len(pts) and pts[idx[c] + 1][0] <= t:
                    idx[c] += 1
                if pts[idx[c]][0] <= t:
                    row += [pts[idx[c]][1], f"{t - pts[idx[c]][0]:.3f}"]
                else:
                    row += ["", ""]
            w.writerow(row)
    return str(p)


def export_mp4(d: Path, out: Path, meta: dict, frames: list, dets: dict, decisions: dict) -> str:
    import cv2
    import numpy as np
    if not frames:
        raise RuntimeError("no video frames in this session")
    ts = [r["t_rx"] for r in frames]
    fps = (len(ts) - 1) / (ts[-1] - ts[0]) if len(ts) > 1 and ts[-1] > ts[0] else 10.0
    w, h = frames[0]["w"], frames[0]["h"]
    p = out / f"{d.name}_overlay.mp4"
    vw = cv2.VideoWriter(str(p), cv2.VideoWriter_fourcc(*"mp4v"), round(fps, 2), (w, h))
    mark = ("REPLAY / SIMULATED" if meta.get("simulated") else "REPLAY")
    last_dets, last_state = [], ""
    col = {"SAFE": (127, 181, 61), "WARNING": (43, 168, 227), "STOP": (78, 72, 240)}
    with open(d / "video.mjpg", "rb") as fh:
        for r in frames:
            fh.seek(r["offset"])
            img = cv2.imdecode(np.frombuffer(fh.read(r["size"]), np.uint8), cv2.IMREAD_COLOR)
            if img is None:
                continue
            if img.shape[1] != w or img.shape[0] != h:
                img = cv2.resize(img, (w, h))
            fno = r["frame"]
            if fno in dets:
                last_dets = dets[fno]
            if fno in decisions:
                last_state = decisions[fno]["shown_state"]
            for ns, _c, name, conf, x1, y1, x2, y2, tid in last_dets:
                c = (255, 156, 185) if ns == "hazard" else (235, 233, 231)
                cv2.rectangle(img, (int(x1), int(y1)), (int(x2), int(y2)), c, 2)
                cv2.putText(img, f"{'#%d ' % tid if tid is not None else ''}{name} {conf:.2f}", (int(x1) + 2,
                            max(12, int(y1) - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, c, 1, cv2.LINE_AA)
            if last_state:
                cv2.rectangle(img, (0, h - 28), (150, h), col.get(last_state, (90, 90, 90)), -1)
                cv2.putText(img, last_state, (8, h - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
            cv2.rectangle(img, (w - 230, h - 26), (w, h), (20, 20, 20), -1)
            cv2.putText(img, f"{mark} t={r['t_rx'] - ts[0]:.2f}s", (w - 225, h - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.45,
                        (255, 255, 255), 1, cv2.LINE_AA)
            vw.write(img)
    vw.release()
    return str(p)


def export_pdf(d: Path, out: Path, meta: dict, frames, decisions, tel, t0, t1) -> str:
    p = out / f"{d.name}_report.pdf"
    sim = bool(meta.get("simulated"))
    pg = Page(p, f"Session report - {meta.get('name', d.name)}", mark_for(sim, True))
    c = meta.get("counts") or {}
    pg.text(f"Folder {d.name}. Created {meta.get('created', '')}. Status {meta.get('status', '')}. "
            f"Duration {f(meta.get('duration_s'), 1)} s. Frames {c.get('frames', len(frames))}, decisions "
            f"{c.get('decisions', len(decisions))}, telemetry samples {c.get('telemetry', '-')}, "
            f"dropped {meta.get('dropped', 0)}.", 9)
    if meta.get("notes"):
        pg.text("Notes: " + meta["notes"], 9)
    w = meta.get("worker") or {}
    if w:
        wt = w.get("weights", {})
        pg.text(f"Perception worker: device {w.get('device')}, torch {w.get('torch')}, config {meta.get('config')}. "
                f"Weights hazard {wt.get('hazard')}, coco {wt.get('coco')}.", 8.5)
    lat = [float(r["latency_ms"]) for r in decisions.values()]
    tr = sorted(float(r["t_result"]) for r in decisions.values())
    fps = (len(tr) - 1) / (tr[-1] - tr[0]) if len(tr) > 2 and tr[-1] > tr[0] else None
    states = {}
    for r in decisions.values():
        states[r["shown_state"]] = states.get(r["shown_state"], 0) + 1
    pg.table(["measure", "value", "target (PROJECT_PLAN.md)", "note"], [
        ["A2 frame-to-decision p50", f(pct(lat, 50), 0) + " ms", "-", "from laptop receive time"],
        ["A2 frame-to-decision p95", f(pct(lat, 95), 0) + " ms", "<= 300 ms", "capture delay not included"],
        ["A3 decisions per second", f(fps, 2), ">= 5 FPS", "whole session"],
        ["decisions SAFE / WARNING / STOP", f"{states.get('SAFE', 0)} / {states.get('WARNING', 0)} / "
                                            f"{states.get('STOP', 0)}", "-", "shown state (latch included)"],
    ], [0.34, 0.2, 0.22, 0.24])
    pg.text("These numbers describe this recording only. " + ("They come from SIMULATED demo sources and are not "
            "hardware evidence." if sim else "Status of A2 / A3 is set by Ahmed on the Evidence page."), 8.5)
    for title, chans, unit in (("Distance", ["serial.us_l", "serial.us_r", "hub.us_l", "hub.us_r"], "cm"),
                               ("Acceleration z", ["imu.68.az", "imu.69.az", "imu.L.az", "imu.R.az"], "g")):
        ser = [(ch, [(t - t0, v) for t, v in tel[ch]]) for ch in chans if ch in tel][:3]
        if ser:
            pg.plot(ser, 0.0, max(1.0, t1 - t0), title, unit, h=200)
    pg.finish(f"GP36 Station session report. Folder {d.name}.")
    return str(p)


# =====================================================================================================================
class EvidenceCtl(QObject):
    changed = Signal()

    def __init__(self, backend, st):
        super().__init__()
        self.b, self.st = backend, st
        self.file = st.data_dir / "evidence_status.json"
        self.criteria = self._parse_plan(st.root / "PROJECT_PLAN.md")
        try:
            self.status = json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.status = {}

    @staticmethod
    def _parse_plan(path: Path) -> list:
        out = []
        try:
            for line in path.read_text(encoding="utf-8").splitlines():
                m = re.match(r"^\|\s*(A\d+)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*$", line)
                if m:
                    out.append({"id": m.group(1), "target": m.group(2), "evidence": m.group(3)})
        except OSError:
            pass
        return out

    def _save(self):
        tmp = self.file.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.status, indent=2), encoding="utf-8")
        tmp.replace(self.file)

    def _get_rows(self):
        out = []
        for c in self.criteria:
            s = self.status.get(c["id"], {})
            out.append({**c, "status": s.get("status", "unverified"), "note": s.get("note", ""),
                        "files": s.get("files", []), "updated": s.get("updated", "")})
        return out

    rows = Property("QVariantList", _get_rows, notify=changed)

    def _get_allowed(self):
        return ALLOWED_STATUS

    allowed = Property("QStringList", _get_allowed, constant=True)

    @Slot(str, str)
    def setStatus(self, cid, status):
        if status not in ALLOWED_STATUS:           # the program never sets a criterion to passed
            self.b.toast.emit(f"'{status}' is not a status this program sets")
            return
        s = self.status.setdefault(cid, {})
        s["status"], s["updated"] = status, datetime.now().isoformat(timespec="seconds")
        self._save()
        self.changed.emit()

    @Slot(str, str)
    def setNote(self, cid, note):
        s = self.status.setdefault(cid, {})
        s["note"], s["updated"] = note, datetime.now().isoformat(timespec="seconds")
        self._save()
        self.changed.emit()

    @Slot(str, str)
    def addFile(self, cid, path):
        if not path:
            return
        path = path.replace("file:///", "")
        s = self.status.setdefault(cid, {})
        files = s.setdefault("files", [])
        if path not in files:
            files.append(path)
        s["updated"] = datetime.now().isoformat(timespec="seconds")
        self._save()
        self.changed.emit()

    @Slot(str, int)
    def removeFile(self, cid, i):
        files = self.status.get(cid, {}).get("files", [])
        if 0 <= i < len(files):
            files.pop(i)                          # removes the link only, never the file
            self._save()
            self.changed.emit()


# =====================================================================================================================
class SystemCtl(QObject):
    changed = Signal()

    def __init__(self, backend, st):
        super().__init__()
        self.b, self.st = backend, st
        self._tests = []
        self._running = False

    def _get_tests(self):
        return self._tests

    selfTest = Property("QVariantList", _get_tests, notify=changed)

    def _get_running(self):
        return self._running

    running = Property(bool, _get_running, notify=changed)

    @Slot()
    def runSelfTest(self):
        if self._running:
            return
        self._running = True
        self._tests = []
        self.changed.emit()
        threading.Thread(target=self._self_test, daemon=True).start()

    def _add(self, name, ok, detail):
        self._tests = self._tests + [{"name": name, "ok": ok, "detail": detail}]
        self.changed.emit()

    def _self_test(self):
        st = self.st
        try:
            from ..core.parsers import parse_test03
            ok = parse_test03("[1 ms] US L 20.0 R -1.0 cm | ENC L 3 (0) R 4 (1) | 0x68 -- | 0x69 --")
            self._add("Serial parser", ok is not None and ok["us_r"] is None, "test03 line read; no-echo = missing")
            free = shutil.disk_usage(st.data_dir).free / 1e9
            self._add("Disk space", free >= rec.MIN_FREE_GB, f"{free:.1f} GB free (recording needs "
                                                              f"{rec.MIN_FREE_GB:.0f} GB)")
            used = rec.folder_gb(st.data_dir)
            self._add("Station data size", used < rec.MAX_TOTAL_GB, f"{used:.2f} GB used of {rec.MAX_TOTAL_GB} GB")
            probe = st.data_dir / "selftest_probe.tmp"
            probe.write_text("ok")
            probe.unlink()
            self._add("Data folder writable", True, str(st.data_dir))
            self._add("STOP latch", st.safety.latched or st.safety.panel.gui_alive(),
                      "latched" if st.safety.latched else "released, GUI heartbeat alive")
            for s in st.bus.snapshot_sources():
                self._add(f"Source {s['name']}", s["state"] in ("live", "off"),
                          f"{s['state']}" + (" (SIMULATED)" if s["simulated"] else "") + (f", {s['detail']}"
                                                                                           if s["detail"] else ""))
            w = st.worker
            if w is None:
                self._add("Detection worker", False, "not started")
            else:
                n0 = w.results
                time.sleep(1.5)
                self._add("Detection worker", w.state == "ready", f"{w.state}, {w.detail}; results in 1.5 s: "
                                                                  f"{w.results - n0}")
            from ..paths import worker_python
            self._add("Main venv python", worker_python(st.root).is_file(), str(worker_python(st.root)))
        except Exception as e:
            self._add("Self test", False, f"error: {e}")
        self._running = False
        self.changed.emit()

    @Slot(result=str)
    def logText(self):
        lines = [f"{t:9.3f}  {s:<8} {x}" for t, s, x in list(self.st.bus.events)[-400:]]
        logs = self.st.data_dir / "logs"
        extra = []
        for name in ("worker_stderr.log", "qml_warnings.log"):
            p = logs / name
            if p.is_file():
                with open(p, "rb") as fh:
                    fh.seek(max(0, fh.seek(0, 2) - 4000))
                    tail = [x for x in fh.read().decode(errors="replace").splitlines()
                            if "'half' is deprecated" not in x][-30:]
                extra.append(f"--- {name} (last lines) ---")
                extra += tail
        return "\n".join(lines + [""] + extra)

    @Slot(result="QVariantList")
    def crashReports(self):
        d = self.st.data_dir / "crash"
        return [str(p) for p in sorted(d.glob("crash_*.txt"), reverse=True)] if d.is_dir() else []

    @Slot(result="QVariantList")
    def configs(self):
        return sorted(p.name for p in (self.st.root / "perception").glob("config*.yaml"))

    @Slot(str, result=str)
    def configText(self, name):
        p = self.st.root / "perception" / name
        try:
            return p.read_text(encoding="utf-8")
        except OSError as e:
            return str(e)

    @Slot(str)
    def useConfig(self, name):
        self.b.setSetting("config", f"perception/{name}")
        self.b.toast.emit(f"Profile {name}: restarting the detection worker")
        if self.st.worker is not None:
            self.b.startWorker()


class Pages(QObject):
    def __init__(self, backend, station):
        super().__init__()
        self.backend, self.st = backend, station
        self._tests = TestsCtl(backend, station)
        self._sessions = SessionsCtl(backend, station)
        self._evidence = EvidenceCtl(backend, station)
        self._system = SystemCtl(backend, station)

    tests = Property(QObject, lambda self: self._tests, constant=True)
    sessions = Property(QObject, lambda self: self._sessions, constant=True)
    evidence = Property(QObject, lambda self: self._evidence, constant=True)
    system = Property(QObject, lambda self: self._system, constant=True)
