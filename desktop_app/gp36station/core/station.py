"""The station: owns the bus, sources, safety latch, perception worker and recorder. No Qt here.

A supervisor thread (20 Hz) checks health: a required source that goes stale or faults, a lost hub link or a dead
worker latches STOP with the reason. The UI only reads snapshots and calls actions.
"""
from __future__ import annotations

import statistics
import threading
import time
from collections import deque
from pathlib import Path

from .bus import Bus, SessionClock, SourceInfo
from .recorder import Recorder, recover_all
from .safety import Safety


def pct(vals, p):
    if not vals:
        return None
    s = sorted(vals)
    k = (len(s) - 1) * p / 100.0
    lo, hi = int(k), min(int(k) + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


class Station:
    def __init__(self, project_root: Path, data_dir: Path, panel_cls, demo: bool = False):
        self.root = Path(project_root)
        self.data_dir = Path(data_dir)
        self.demo = demo
        self.clock = SessionClock()
        self.bus = Bus(self.clock)
        self.safety = Safety(panel_cls)
        self.camera = None
        self.serial = None
        self.hub = None
        self.worker = None
        self._demo_procs = []
        self._hub_sim = None
        self.recorder = Recorder(self.data_dir / "sessions", self.clock)
        self.recovered = recover_all(self.data_dir / "sessions")
        self.result = None                  # newest worker result (dict) + "dets"
        self.result_frame = None            # Frame the result belongs to (for drawing boxes on the right picture)
        self.frames_by_seq: dict = {}
        self.latency_ms = deque(maxlen=3000)    # A2: receive -> decision, per decision
        self.decision_t = deque(maxlen=3000)    # A3: decision times
        self.state_history = deque(maxlen=4000)  # (t, shown state)
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._sup = None
        self.listeners_frame = []           # UI callbacks(frame)
        self.listeners_result = []          # UI callbacks(result)
        self.bus.listeners.append(self._on_sample)
        self.bus.event_listeners.append(self._on_event)

    # ----- life cycle -----
    def start(self) -> "Station":
        self._sup = threading.Thread(target=self._supervise, name="supervisor", daemon=True)
        self._sup.start()
        return self

    def close(self) -> None:
        self.safety.stop("program-exit")
        if self.recorder.recording:
            self.recorder.stop("program closed")
        self._stop.set()
        for name in ("camera", "serial", "hub"):
            self.disconnect(name)
        if self.worker:
            self.worker.close()
        if self._hub_sim:
            self._hub_sim.close()
        for p in self._demo_procs:
            try:
                p.kill()
            except Exception:
                pass

    # ----- sources -----
    def connect_camera(self, address: str, simulated: bool = False):
        from ..sources.camera import MjpegCamera
        self.disconnect("camera")
        cam = MjpegCamera(self.bus, address, simulated=simulated)
        cam.subscribers.append(self._on_frame)
        self.camera = cam.start()
        return cam

    def connect_serial(self, port_factory, label: str, simulated: bool = False):
        from ..sources.serial_src import LineSource
        self.disconnect("serial")
        self.serial = LineSource(self.bus, port_factory, simulated=simulated, label=label).start()
        return self.serial

    def connect_hub(self, ip: str, simulated: bool = False, data_port: int = 5006, cmd_port: int = 5005):
        from hub_link import HubLink                 # existing project code
        from ..sources.hub_src import HubSource
        self.disconnect("hub")
        link = HubLink(ip, cmd_port=cmd_port, data_port=data_port, drive_lease_s=0.5)
        link.start()
        self.hub = HubSource(self.bus, link, simulated=simulated).start()
        self.safety.attach_link(link, simulated)
        return self.hub

    def disconnect(self, name: str) -> None:
        src = getattr(self, name, None)
        if src is None:
            return
        setattr(self, name, None)
        try:
            src.close()
        except Exception:
            pass
        info = self.bus.sources.get(name)
        if info:
            info.state = "off"
        self.safety.clear_fault(f"{name}-stale")
        self.safety.clear_fault(f"{name}-fault")
        # taking a source away on purpose is not a fault, but the pod must not keep going on old data: latch STOP
        self.safety.stop(f"{name}-disconnected")
        if name == "hub":
            from .safety import NullLink
            self.safety.attach_link(NullLink(), False)

    def start_demo(self, cam_port: int = 8091, data_port: int = 5006, cmd_port: int = 5005,
                   serial_factory=None) -> None:
        """HubSim + fake serial feed + fake camera process. All SIMULATED."""
        from ..sources import demo
        self._hub_sim = demo.start_hub_sim(self.root, data_port=data_port, cmd_port=cmd_port)
        self.connect_hub("127.0.0.1", simulated=True, data_port=data_port, cmd_port=cmd_port)
        self.connect_serial(serial_factory or (lambda: demo.FakeTest03Port()), "SIMULATED test03 feed",
                            simulated=True)
        p = demo.start_fake_camera_process(cam_port, self.root)
        self._demo_procs.append(p)
        demo.wait_port(cam_port, 15)
        self.connect_camera(f"127.0.0.1:{cam_port}", simulated=True)

    # ----- worker -----
    def start_worker(self, config: Path, device: str = "auto") -> None:
        from ..paths import worker_python
        from ..worker.client import WorkerClient
        if self.worker:
            self.worker.close()
        logs = self.data_dir / "logs"
        logs.mkdir(exist_ok=True)
        self.bus.register(SourceInfo("worker", "worker", simulated=False, stale_after_s=3.0))
        self.bus.set_state("worker", "connecting", "loading models")
        self.worker = WorkerClient(worker_python(self.root), self.root, config, device, clock=self.clock.now,
                                   on_result=self._on_result, on_dead=self._on_worker_dead,
                                   on_hello=self._on_worker_hello, log_path=logs / "worker_stderr.log")
        self.worker.start()

    def restart_worker(self) -> None:
        if self.worker is None:
            return
        self.bus.set_state("worker", "connecting", "restarting")
        self.worker.restart()

    def _on_worker_hello(self, hello: dict) -> None:
        self.safety.clear_fault("worker-dead")
        self.bus.set_state("worker", "live", hello.get("device", ""))
        self.bus.event("worker", f"ready on {hello.get('device')} (load {hello.get('load_ms')} ms)")

    def _on_worker_dead(self, reason: str) -> None:
        self.bus.set_state("worker", "fault", reason)
        self.safety.fault("worker-dead")
        self.safety.set_perception(None, [])

    # ----- data flow -----
    def _on_frame(self, frame) -> None:
        with self._lock:
            self.frames_by_seq[frame.seq] = frame
            if len(self.frames_by_seq) > 8:
                for k in sorted(self.frames_by_seq)[:-8]:
                    del self.frames_by_seq[k]
        if self.worker is not None:
            self.worker.submit(frame.seq, frame.bgr, frame.t_rx)
        if self.recorder.recording:
            self.recorder.frame(frame.seq, frame.jpeg, frame.t_rx, frame.w, frame.h)
        for fn in list(self.listeners_frame):
            fn(frame)

    def _on_result(self, r: dict) -> None:
        t_res = self.clock.now()
        r["t_result"] = t_res
        r["latency_ms"] = (t_res - r["t_rx"]) * 1000.0
        with self._lock:
            r["frame"] = self.frames_by_seq.get(r["seq"])
            self.result = r
            self.latency_ms.append((t_res, r["latency_ms"]))
            self.decision_t.append(t_res)
        self.bus.touch("worker", t_res)
        self.safety.set_perception(r["state"], r["reasons"])
        shown, _ = self.safety.shown_state()
        if self.recorder.recording:
            self.recorder.decision({**r, "frame": r["seq"], "shown_state": shown})
        for fn in list(self.listeners_result):
            fn(r)

    def _on_event(self, t, source, text) -> None:
        if self.recorder.recording:
            self.recorder.event(t, source, text)

    def _on_sample(self, smp) -> None:
        if self.recorder.recording:
            self.recorder.sample(smp)

    # ----- supervisor -----
    def _supervise(self) -> None:
        while not self._stop.wait(0.05):
            now = self.clock.now()
            self.bus.refresh_health(now)
            for s in list(self.bus.sources.values()):
                if s.name == "worker":
                    continue
                connected = getattr(self, s.name, None) is not None
                if not connected or not s.required:
                    continue
                for kind in ("stale", "fault"):
                    reason = f"{s.name}-{kind}"
                    if s.state == kind:
                        if reason not in self.safety.auto_reasons:
                            self.safety.fault(reason)
                    else:
                        self.safety.clear_fault(reason)
            if self.worker is not None:
                self.worker.check()
            # perception input stale (camera connected but no decision for > 1 s while the worker is ready)
            if self.worker is not None and self.worker.state == "ready" and self.camera is not None:
                last = self.decision_t[-1] if self.decision_t else None
                if last is not None and now - last > 1.0:
                    if "fsm-stale" not in self.safety.auto_reasons:
                        self.safety.fault("fsm-stale")
                else:
                    self.safety.clear_fault("fsm-stale")
            # a perception result older than 1 s is not shown as the current state (e.g. camera taken away)
            if self.safety.perception_state is not None and (not self.decision_t or now - self.decision_t[-1] > 1.0):
                self.safety.set_perception(None, [])
            st, _ = self.safety.shown_state()
            if not self.state_history or self.state_history[-1][1] != st or now - self.state_history[-1][0] > 0.5:
                self.state_history.append((now, st))

    # ----- measurements (A2 / A3) -----
    def perf(self, window_s: float = 10.0) -> dict:
        now = self.clock.now()
        with self._lock:
            lat = [v for t, v in self.latency_ms if now - t <= window_s]
            dec = [t for t in self.decision_t if now - t <= window_s]
        fps = (len(dec) - 1) / (dec[-1] - dec[0]) if len(dec) > 2 and dec[-1] > dec[0] else None
        return {"a2_p50_ms": pct(lat, 50), "a2_p95_ms": pct(lat, 95), "a3_fps": fps, "n": len(lat),
                "window_s": window_s}

    def stop_all(self, source: str = "button") -> None:
        self.safety.stop(source)
        self.bus.event("operator", f"STOP ({source})")
