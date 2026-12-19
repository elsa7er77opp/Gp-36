"""Hub over UDP through the existing hardware/laptop/hub_link.py HubLink (not re-implemented).

A poll thread copies HubLink's latest status and new IMU samples onto the bus with receive time and source time.
For the real hub (firmware not flashed yet) the program only sends the STOP heartbeat (HubLink default).
"""
from __future__ import annotations

import threading

from ..core.bus import Bus, SourceInfo
from ..core.hubinfo import ImuWatch

HUB_CHANNELS = ["hub.vbat", "hub.luna", "hub.us_l", "hub.us_r", "hub.enc_l", "hub.enc_r", "hub.mot_l", "hub.mot_r",
                "hub.reasons", "hub.rssi"]


class HubSource:
    def __init__(self, bus: Bus, link, name: str = "hub", simulated: bool = False, poll_hz: float = 50.0):
        self.bus = bus
        self.link = link
        self.link.simulated = simulated          # read by core.safety
        self.name = name
        self.info = bus.register(SourceInfo(name, "hub", simulated=simulated, stale_after_s=0.5))
        self.dt = 1.0 / poll_hz
        self._stop = threading.Event()
        self._thread = None
        self._last_seq = None
        self._last_imu_t = None
        self._last_imu = None                    # last sample dict taken from HubLink's list (identity, not time)
        self._imu_n = 0
        self.imu_every = 4
        self.imu_watch = ImuWatch(bus, name)      # MISSING / back events for each IMU (every sample, not decimated)

    def start(self) -> "HubSource":
        self.bus.set_state(self.name, "connecting", f"UDP {self.link.esp[0]}")
        self._thread = threading.Thread(target=self._run, name="hub-poll", daemon=True)
        self._thread.start()
        return self

    def close(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)
        try:
            self.link.close()                    # HubLink.close() always sends STOP last
        except Exception:
            pass
        self.bus.set_state(self.name, "off", "closed")

    def _run(self) -> None:
        while not self._stop.wait(self.dt):
            s = self.link.latest()
            age = self.link.status_age_s()
            if s is None or age is None:
                continue
            if s["seq"] == self._last_seq:
                continue
            self._last_seq = s["seq"]
            t_rx = max(0.0, self.bus.clock.now() - age)
            t_src = s["t_us"] / 1e6
            if self.info.state != "live":
                self.bus.set_state(self.name, "live", f"UDP {self.link.esp[0]}")
            self.bus.touch(self.name, t_rx)
            put = self.bus.put
            put(self.name, "hub.vbat", s["vbat_mv"] / 1000.0 if s["vbat_mv"] > 0 else None, t_src, t_rx)
            put(self.name, "hub.luna", s["luna_cm"] / 100.0 if s["luna_cm"] > 0 else None, t_src, t_rx)
            for k, f in (("us_l", "us_l_cm"), ("us_r", "us_r_cm")):
                put(self.name, f"hub.{k}", s[f] if s[f] >= 0 else None, t_src, t_rx)
            for k in ("enc_l", "enc_r", "mot_l", "mot_r", "reasons", "rssi"):
                put(self.name, f"hub.{k}", s[k], t_src, t_rx)
            self._poll_imu(t_rx)

    def _poll_imu(self, t_rx: float) -> None:
        with self.link._lock:                    # HubLink keeps samples in state.imu under its lock
            samples = list(self.link.state.imu[-200:])
        # New samples = those after the last one taken, found by identity in HubLink's list. Not by hub time: the
        # hub clock starts again after a hub reset (EN, power) or the micros() wrap after 71.6 min, and a time test
        # then skipped every later sample (bug 2026-12-18 21:55: IMU plots empty, other hub plots fine).
        start = 0
        for i in range(len(samples) - 1, -1, -1):
            if samples[i] is self._last_imu:
                start = i + 1
                break
        for smp in samples[start:]:
            self._last_imu = smp
            t = smp["t_us"]
            if self._last_imu_t is not None and t < self._last_imu_t - 1_000_000:
                self.bus.event(self.name, f"hub clock restarted ({self._last_imu_t / 1e6:.1f} s -> {t / 1e6:.1f} s): "
                                          "hub reset or 71.6 min wrap", t_rx)
            self._last_imu_t = t
            for side in ("L", "R"):
                self.imu_watch.sample(side, smp.get(f"ax{side}") is None, t_rx)
            self._imu_n += 1
            if self._imu_n % self.imu_every:      # screen history at 1/imu_every of the rate (recorder keeps all)
                continue
            for side in ("L", "R"):
                for k in ("ax", "ay", "az", "gx", "gy", "gz"):
                    self.bus.put(self.name, f"imu.{side}.{k}", smp.get(f"{k}{side}"), t / 1e6, t_rx)
