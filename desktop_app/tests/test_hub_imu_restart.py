"""Bug 2026-12-18 21:55 (real hub): IMU plots empty while 'IMU L ok / IMU R ok' and the other hub plots work.
Cause: HubSource picked new IMU samples by hub time (t_us > last seen). The hub clock starts again after a hub reset
(EN, power) or the micros() wrap after 71.6 min, so every later sample was skipped. No hardware: a fake link."""
import threading
import types

from gp36station.core.bus import Bus
from gp36station.sources.hub_src import HubSource


class FakeLink:
    def __init__(self):
        self.esp = ("172.20.10.4", 5005)
        self._lock = threading.Lock()
        self.state = types.SimpleNamespace(imu=[])

    def add(self, t0_us, n, ax=0.5):
        with self._lock:
            for k in range(n):
                s = {"seq": 1, "t_us": t0_us + k * 5000}
                for side in ("L", "R"):
                    s.update({f"{q}{side}": (ax if q == "ax" else 0.0) for q in ("ax", "ay", "az", "gx", "gy", "gz")})
                self.state.imu.append(s)
            del self.state.imu[:-4000]

    def close(self):
        pass


def test_imu_samples_still_reach_the_bus_after_hub_clock_restarts():
    bus = Bus()
    link = FakeLink()
    hub = HubSource(bus, link)
    link.add(4_000_000_000, 40)                 # hub up for ~66 min
    hub._poll_imu(1.0)
    n1 = len(bus.history("imu.L.ax"))
    assert n1 == 10                              # every 4th of 40
    link.add(2_000_000, 40, ax=0.9)              # hub reset (EN / power) or micros() wrap: clock starts again
    hub._poll_imu(2.0)
    link.add(2_200_000, 40, ax=0.9)
    hub._poll_imu(3.0)
    h = bus.history("imu.L.ax")
    assert len(h) == n1 + 20, len(h)             # the 80 new samples arrive (1 in 4 kept for the screen)
    assert h[-1] == (3.0, 0.9)
    assert any("clock restarted" in e[2] for e in bus.events)


def test_imu_samples_are_not_repeated():
    bus = Bus()
    link = FakeLink()
    hub = HubSource(bus, link)
    hub.imu_every = 1
    link.add(1_000_000, 30)
    for t in (1.0, 1.1, 1.2):                    # polls with no new samples add nothing
        hub._poll_imu(t)
    assert len(bus.history("imu.L.ax")) == 30
    link.add(1_150_000, 5)                       # next packet
    hub._poll_imu(1.3)
    assert len(bus.history("imu.L.ax")) == 35
    link.add(1_175_000, 300)                     # more than the 200-sample window between two polls
    hub._poll_imu(1.4)
    assert len(bus.history("imu.L.ax")) == 35 + 200


def test_imu_watch_shows_no_samples_when_the_imu_stream_stops():
    bus = Bus()
    link = FakeLink()
    hub = HubSource(bus, link)
    link.add(1_000_000, 8)
    hub._poll_imu(1.0)
    snap = hub.imu_watch.snapshot()
    assert snap["L"]["missing"] is False and snap["L"]["last"] == 1.0
