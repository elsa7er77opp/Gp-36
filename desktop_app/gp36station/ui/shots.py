"""Screenshot tour (design pass) and smoke tour (package test). Both drive the real program, nothing is faked:
the states shown are produced by real actions (resume, killing the worker, stopping a source)."""
from __future__ import annotations

import json
import time
from pathlib import Path

from PySide6.QtCore import QTimer

PAGES = ["live", "sensors", "camera", "tests", "sessions", "evidence", "system"]


class _Tour:
    def __init__(self, app, win, backend):
        self.app, self.win, self.backend = app, win, backend
        self.steps = []
        self.i = 0

    def add(self, delay_ms, fn):
        self.steps.append((delay_ms, fn))

    def run(self):
        self._next()

    def _next(self):
        if self.i >= len(self.steps):
            return
        delay, fn = self.steps[self.i]
        self.i += 1

        def go():
            try:
                fn()
            except Exception as e:  # keep the tour going, record the problem
                self.errors.append(f"step {self.i}: {e!r}")
            self._next()
        QTimer.singleShot(delay, go)

    def page(self, i):
        self.win.setProperty("page", i)

    def call(self, fn):
        from PySide6.QtCore import QMetaObject
        QMetaObject.invokeMethod(self.win, fn)


class ScreenTour(_Tour):
    def __init__(self, app, win, backend, out: Path, tag: str = "", pages=None):
        super().__init__(app, win, backend)
        self.out = Path(out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.tag = tag
        self.errors = []
        self.saved = []
        st = backend.st
        for i, name in enumerate(PAGES):
            self.add(300, lambda i=i: self.page(i))
            self.add(1200, lambda name=name: self.shot(name))
        if backend.demo:
            # real state changes, not drawn ones
            self.add(100, lambda: self.page(0))
            self.add(200, lambda: (st.safety.request_resume(), st.safety.confirm_resume()))
            self.add(2500, lambda: self.shot("live_resumed"))
            self.add(9000, lambda: self.shot("live_resumed_later"))
            self.add(100, lambda: backend.killWorker())
            self.add(1500, lambda: self.shot("live_worker_killed"))
            self.add(100, lambda: self.win.setProperty("page", 6))
            self.add(800, lambda: self.shot("system_worker_fault"))
            self.add(100, lambda: backend.restartWorker())
            self.add(100, lambda: self.page(0))
            # dialogs and modes
            self.add(300, lambda: self.call("askResume"))
            self.add(600, lambda: self.shot("resume_dialog"))
            self.add(100, lambda: (self.call("closePopups"), backend.cancelResume()))
            self.add(300, lambda: self.call("showPalette"))
            self.add(600, lambda: self.shot("command_palette"))
            self.add(100, lambda: self.call("closePopups"))
            self.add(300, lambda: self.call("togglePresent"))
            self.add(1500, lambda: self.shot("presentation"))
            self.add(100, lambda: self.call("togglePresent"))
            if pages is not None:
                # a guided test in progress, then a short recording replayed
                self.add(200, lambda: (self.page(3), pages.tests.begin("tape", {})))
                self.add(300, lambda: pages.tests.sample())
                self.add(2500, lambda: self.shot("tests_running"))
                self.add(100, lambda: (pages.tests.reset(), backend.toggleRecord("tour")))
                self.add(4000, lambda: backend.toggleRecord(""))
                self.add(500, lambda: (pages.sessions.refresh(), self.page(4),
                                       pages.sessions.select(pages.sessions.property("sessions")[0]["path"])))
                self.add(300, lambda: pages.sessions.seek(pages.sessions.t0 + 2.0))
                self.add(1200, lambda: self.shot("sessions_replay"))
                self.add(100, lambda: self.page(6))
                self.add(100, lambda: pages.system.runSelfTest())
                self.add(3000, lambda: self.shot("system_selftest_done"))
        self.add(500, self.finish)

    def shot(self, name):
        img = self.win.grabWindow()
        p = self.out / f"{name}{('_' + self.tag) if self.tag else ''}.png"
        img.save(str(p))
        self.saved.append(str(p))

    def finish(self):
        (self.out / f"_tour{('_' + self.tag) if self.tag else ''}.json").write_text(
            json.dumps({"saved": self.saved, "errors": self.errors}, indent=2), encoding="utf-8")
        self.app.quit()


class SmokeTour(_Tour):
    """Visit every page, check the window answers and the live data flows, write a JSON result, quit."""

    def __init__(self, app, win, backend, wait_s: float, out: Path):
        super().__init__(app, win, backend)
        self.out = Path(out)
        self.errors = []
        self.result = {"pages": {}, "started": time.strftime("%Y-%m-%d %H:%M:%S")}
        for i, name in enumerate(PAGES):
            self.add(200, lambda i=i: self.page(i))
            self.add(int(wait_s * 1000), lambda name=name, i=i: self.check(name, i))
        self.add(200, self.finish)

    def check(self, name, i):
        snap = self.backend._snap
        img = self.win.grabWindow()
        self.result["pages"][name] = {"page_index_shown": self.win.property("page") == i,
                                      "screenshot_ok": not img.isNull() and img.width() > 100,
                                      "state": snap.get("state"), "sources": [(s["name"], s["state"])
                                                                              for s in snap.get("sources", [])]}

    def finish(self):
        b = self.backend
        self.result.update(errors=self.errors, start_ms=getattr(b, "start_ms", None),
                           start_ms_process=getattr(b, "start_ms_process", None),
                           worker=b._snap.get("worker", {}), perf=b._snap.get("perf"),
                           all_pages_ok=all(v["page_index_shown"] and v["screenshot_ok"]
                                            for v in self.result["pages"].values()) and not self.errors)
        self.out.write_text(json.dumps(self.result, indent=2, default=str), encoding="utf-8")
        self.app.quit()


class SoakRun:
    """--soak S: resume once (real two-step action), then every 10 s log memory, threads, worker and source states;
    quit after S seconds. Used for the phase-2 check (10 min without exception or growing memory)."""

    def __init__(self, app, win, backend, seconds: float, out: Path, record: bool = False):
        import psutil
        self.record = record
        self.app, self.win, self.b = app, win, backend
        self.seconds, self.out = seconds, Path(out)
        self.proc = psutil.Process()
        self.rows = []
        self.t0 = time.monotonic()
        self.timer = QTimer()
        self.timer.setInterval(10_000)
        self.timer.timeout.connect(self.sample)

    def run(self):
        st = self.b.st
        st.safety.request_resume()
        st.safety.confirm_resume()
        if self.record:
            self.b.toggleRecord("soak recording")
        self.timer.start()
        self.sample()

    def sample(self):
        import threading
        snap = self.b._snap
        w = self.b.st.worker
        self.rows.append({
            "t_s": round(time.monotonic() - self.t0, 1), "rss_mb": round(self.proc.memory_info().rss / 1e6, 1),
            "threads": threading.active_count(), "state": snap.get("state"),
            "worker": w.state if w else None, "results": w.results if w else 0,
            "sources": {s["name"]: s["state"] for s in snap.get("sources", [])},
            "exceptions": getattr(self.app, "gp36_exceptions", 0),
            "paint_p95_ms": snap.get("paintP95"), "a2_p95_ms": (snap.get("perf") or {}).get("a2_p95_ms"),
            "a3_fps": (snap.get("perf") or {}).get("a3_fps")})
        rec = self.b.st.recorder
        if self.record:
            from ..core.recorder import free_gb
            self.rows[-1].update(recording=rec.recording, rec_counts=dict(rec.counts), rec_dropped=rec.dropped,
                                 rec_stop_reason=rec.stop_reason, free_gb=round(free_gb(rec.dir), 2))
        self.out.write_text(json.dumps(self.rows, indent=1), encoding="utf-8")
        if time.monotonic() - self.t0 >= self.seconds:
            self.timer.stop()
            if self.record and rec.recording:
                d = rec.stop("soak finished")
                self.rows.append({"session": str(d), "final_counts": dict(rec.counts), "dropped": rec.dropped})
                self.out.write_text(json.dumps(self.rows, indent=1), encoding="utf-8")
            self.app.quit()


class PerfRun:
    """--perf S: UI performance with SIMULATED sources and the worker. Phase A (S s): Live page (video + boxes) in the
    main window. Phase B (S s): Sensors page (six plots) in the main window AND the picture in a detached window.
    Per window: frames rendered per second, and frame cost = beforeSynchronizing -> frameSwapped (with the basic render
    loop this includes the Python paint of the picture and plots). 16.7 ms cost = 60 fps budget."""

    def __init__(self, app, win, backend, seconds: float, out: Path):
        self.app, self.win, self.b, self.S, self.out = app, win, backend, seconds, Path(out)
        self.res = {}

    def _watch(self, w, key):
        d = {"frames": 0, "cost": [], "t": None}
        w.beforeSynchronizing.connect(lambda: d.__setitem__("t", time.perf_counter()))
        def swapped():
            d["frames"] += 1
            if d["t"] is not None:
                d["cost"].append((time.perf_counter() - d["t"]) * 1000)
        w.frameSwapped.connect(swapped)
        self.watch[key] = d

    def _summary(self, secs):
        out = {}
        for k, d in self.watch.items():
            c = sorted(d["cost"])
            pick = (lambda q: round(c[min(len(c) - 1, int(q * len(c)))], 2) if c else None)
            out[k] = {"fps": round(d["frames"] / secs, 1), "frames": d["frames"], "cost_p50_ms": pick(0.5),
                      "cost_p95_ms": pick(0.95), "cost_max_ms": round(c[-1], 2) if c else None}
        return out

    def run(self):
        from . import items
        st = self.b.st
        st.safety.request_resume()
        st.safety.confirm_resume()
        self.win.setProperty("page", 0)
        items.PAINT_LAT_MS.clear()
        self.watch = {}
        self._watch(self.win, "main_live")
        self.tA = time.perf_counter()
        QTimer.singleShot(int(self.S * 1000), self.phase_b)

    def phase_b(self):
        from PySide6.QtCore import QMetaObject, Q_ARG
        from PySide6.QtQuick import QQuickWindow
        from . import items
        secs = time.perf_counter() - self.tA
        self.res["A_live_page"] = self._summary(secs)
        lat = sorted(items.PAINT_LAT_MS)
        self.res["A_live_page"]["picture_on_screen_ms"] = {
            "n": len(lat), "p50": round(lat[len(lat) // 2], 1) if lat else None,
            "p95": round(lat[int(0.95 * (len(lat) - 1))], 1) if lat else None}
        self.res["A_live_page"]["seconds"] = round(secs, 1)
        try:
            self.win.setProperty("page", 1)
            QMetaObject.invokeMethod(self.win, "detach", Q_ARG("QVariant", "video"))
        except Exception as e:
            self.res["detach_error"] = repr(e)
        self.app.processEvents()
        wins = [w for w in self.win.findChildren(QQuickWindow)]
        items.PAINT_LAT_MS.clear()
        self.watch = {}
        self._watch(self.win, "main_sensors_6_plots")
        for i, w in enumerate(wins):
            self._watch(w, f"detached_{i}")
        self.tB = time.perf_counter()
        QTimer.singleShot(int(self.S * 1000), self.finish)

    def finish(self):
        from . import items
        secs = time.perf_counter() - self.tB
        self.res["B_six_plots_plus_detached_picture"] = self._summary(secs)
        lat = sorted(items.PAINT_LAT_MS)
        self.res["B_six_plots_plus_detached_picture"]["picture_on_screen_ms"] = {
            "n": len(lat), "p50": round(lat[len(lat) // 2], 1) if lat else None,
            "p95": round(lat[int(0.95 * (len(lat) - 1))], 1) if lat else None}
        self.res["B_six_plots_plus_detached_picture"]["seconds"] = round(secs, 1)
        self.res["start_ms_window_shown"] = getattr(self.b, "start_ms", None)
        self.res["start_ms_since_process"] = getattr(self.b, "start_ms_process", None)
        self.res["perf"] = self.b._snap.get("perf")
        self.res["camera_fps_note"] = "the SIMULATED camera sends 15 fps; picture repaints follow it"
        self.out.write_text(json.dumps(self.res, indent=2), encoding="utf-8")
        self.app.quit()
