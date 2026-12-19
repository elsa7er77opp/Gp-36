"""Session clock and the sample bus. No Qt here, so it is testable on its own.

Every value carries: source name, channel, value (None = missing), source time (the device's own clock, if it sends
one), receive time on the session clock, and therefore an age. Missing values stay None - they are never turned into 0
and never replaced by the last value.
"""
from __future__ import annotations

import threading
import time
import bisect
from collections import deque
from dataclasses import dataclass, field


class SessionClock:
    """One clock for the whole program: seconds since start (monotonic), plus the wall time of the start."""

    def __init__(self):
        self.t0_ns = time.perf_counter_ns()
        self.wall0 = time.time()

    def now(self) -> float:
        return (time.perf_counter_ns() - self.t0_ns) / 1e9

    def wall(self, t: float) -> float:
        return self.wall0 + t


@dataclass
class Sample:
    source: str
    channel: str
    value: float | None
    t_rx: float                 # session clock, s
    t_src: float | None = None  # device clock, s (as sent by the device)


@dataclass
class SourceInfo:
    name: str
    kind: str                   # camera / serial / hub / worker
    simulated: bool = False
    state: str = "off"          # off, connecting, live, stale, fault
    detail: str = ""
    last_rx: float | None = None
    stale_after_s: float = 1.0
    required: bool = True       # a required source that goes stale or faults leads to STOP


# Default staleness per channel prefix (s). test03 sends a line about every 0.2 s.
STALE_S = {"serial.": 1.0, "hub.": 0.5, "imu.": 0.5, "cam.": 1.0, "det.": 1.0}


def stale_limit(channel: str) -> float:
    for k, v in STALE_S.items():
        if channel.startswith(k):
            return v
    return 1.0


@dataclass
class Reading:
    value: float | None
    age_s: float | None
    source: str
    stale: bool
    simulated: bool


def _t_of(p):
    return p[0]


class Bus:
    """Thread-safe latest value + history per channel, and the health of every source."""

    def __init__(self, clock: SessionClock | None = None, history_s: float = 600.0, max_points: int = 15_000):
        self.clock = clock or SessionClock()
        self._lock = threading.Lock()
        self._latest: dict[str, Sample] = {}
        self._hist: dict[str, deque] = {}
        self.history_s = history_s
        self.max_points = max_points
        self.sources: dict[str, SourceInfo] = {}
        self.listeners: list = []      # callables(sample), called in the source thread (keep them short)
        self.events: deque = deque(maxlen=2000)   # (t, source, text)
        self.event_listeners: list = []            # callables(t, source, text)

    # ----- sources -----
    def register(self, info: SourceInfo) -> SourceInfo:
        with self._lock:
            self.sources[info.name] = info
        return info

    def set_state(self, name: str, state: str, detail: str = "") -> None:
        with self._lock:
            s = self.sources.get(name)
            if s is None:
                return
            changed = s.state != state
            s.state, s.detail = state, detail
        if changed:
            self.event(name, f"{state}{': ' + detail if detail else ''}")

    def event(self, source: str, text: str, t: float | None = None) -> None:
        t = self.clock.now() if t is None else t
        self.events.append((t, source, text))
        for fn in list(self.event_listeners):
            fn(t, source, text)

    def is_simulated(self) -> bool:
        with self._lock:
            return any(s.simulated and s.state in ("live", "connecting", "stale") for s in self.sources.values())

    # ----- samples -----
    def put(self, source: str, channel: str, value, t_src: float | None = None, t_rx: float | None = None) -> Sample:
        t = self.clock.now() if t_rx is None else t_rx
        if value is not None:
            value = float(value)
        smp = Sample(source, channel, value, t, t_src)
        with self._lock:
            self._latest[channel] = smp
            h = self._hist.get(channel)
            if h is None:
                h = self._hist[channel] = deque(maxlen=self.max_points)
            h.append((t, value))
            while h and t - h[0][0] > self.history_s:
                h.popleft()
            src = self.sources.get(source)
            if src is not None:
                src.last_rx = t
        for fn in list(self.listeners):
            fn(smp)
        return smp

    def touch(self, source: str, t_rx: float | None = None) -> None:
        """Mark a source as heard from (for sources without numeric samples, like the camera)."""
        with self._lock:
            src = self.sources.get(source)
            if src is not None:
                src.last_rx = self.clock.now() if t_rx is None else t_rx

    def read(self, channel: str, now: float | None = None) -> Reading | None:
        """Latest reading with its age; None if this channel never had a sample."""
        now = self.clock.now() if now is None else now
        with self._lock:
            smp = self._latest.get(channel)
            if smp is None:
                return None
            src = self.sources.get(smp.source)
            sim = bool(src and src.simulated)
        age = max(0.0, now - smp.t_rx)
        return Reading(smp.value, age, smp.source, age > stale_limit(channel), sim)

    def history(self, channel: str, t_from: float | None = None, t_to: float | None = None) -> list:
        with self._lock:
            h = list(self._hist.get(channel, ()))
        if t_from is None and t_to is None:
            return h
        # points are appended in receive-time order, so the window is found by binary search (plots ask 30x/s)
        i = 0 if t_from is None else bisect.bisect_left(h, t_from, key=_t_of)
        j = len(h) if t_to is None else bisect.bisect_right(h, t_to, key=_t_of)
        return h[i:j]

    def channels(self) -> list[str]:
        with self._lock:
            return sorted(self._hist)

    # ----- health -----
    def refresh_health(self, now: float | None = None) -> list[SourceInfo]:
        """Update live/stale from receive times. Returns the sources that just went stale."""
        now = self.clock.now() if now is None else now
        went_stale, changed = [], []
        with self._lock:
            for s in self.sources.values():
                if s.state in ("live", "stale") and s.last_rx is not None:
                    new = "stale" if now - s.last_rx > s.stale_after_s else "live"
                    if new != s.state:
                        s.state = new
                        if new == "stale":
                            went_stale.append(s)
                        changed.append((now, s.name, new))
        for t, name, text in changed:
            self.event(name, text, t)
        return went_stale

    def snapshot_sources(self, now: float | None = None) -> list[dict]:
        now = self.clock.now() if now is None else now
        with self._lock:
            return [dict(name=s.name, kind=s.kind, simulated=s.simulated, state=s.state, detail=s.detail,
                         age_s=None if s.last_rx is None else round(now - s.last_rx, 3), required=s.required)
                    for s in self.sources.values()]
