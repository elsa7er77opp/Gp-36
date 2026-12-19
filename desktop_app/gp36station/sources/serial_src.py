"""ESP32 DevKit running test03_all_sensors over USB serial (115200 baud, one line about every 0.2 s), or any line
feed in the same text format (the --demo fake feed). Opening a real COM port happens only when Ahmed presses Connect.
"""
from __future__ import annotations

import threading
import time

from ..core.bus import Bus, SourceInfo
from ..core.parsers import IMU_ADDRS, IMU_KEYS, parse_test03

CHANNELS = ["serial.us_l", "serial.us_r", "serial.enc_l", "serial.enc_r"] + [
    f"imu.{a}.{k}" for a in IMU_ADDRS for k in IMU_KEYS]


def publish_test03(bus: Bus, source: str, d: dict, t_rx: float) -> None:
    t_src = d["t_ms"] / 1000.0
    for k in ("us_l", "us_r", "enc_l", "enc_r"):
        bus.put(source, f"serial.{k}", d[k], t_src, t_rx)
    for a in IMU_ADDRS:
        imu = d["imu"][a]
        for k in IMU_KEYS:
            bus.put(source, f"imu.{a}.{k}", None if imu is None else imu[k], t_src, t_rx)


class LineSource:
    """Reads text lines from `readline()` (a pyserial port or a fake feed) in its own thread."""

    def __init__(self, bus: Bus, port_factory, name: str = "serial", simulated: bool = False, label: str = ""):
        self.bus = bus
        self.port_factory = port_factory
        self.name = name
        self.label = label
        self.info = bus.register(SourceInfo(name, "serial", simulated=simulated, stale_after_s=1.0))
        self._stop = threading.Event()
        self._thread = None
        self._port = None
        self.lines_ok = 0
        self.lines_bad = 0
        self.raw_tail: list[str] = []
        self.line_listeners: list = []         # callables(line, parsed, t_rx) - used by the recorder

    def start(self) -> "LineSource":
        self._thread = threading.Thread(target=self._run, name=f"{self.name}-lines", daemon=True)
        self._thread.start()
        return self

    def close(self) -> None:
        self._stop.set()
        p = self._port
        if p is not None:
            try:
                p.close()
            except Exception:
                pass
        if self._thread:
            self._thread.join(timeout=2)
        self.bus.set_state(self.name, "off", "closed")

    def write(self, data: bytes) -> None:
        if self._port is not None and hasattr(self._port, "write"):
            self._port.write(data)

    def _run(self) -> None:
        while not self._stop.is_set():
            self.bus.set_state(self.name, "connecting", self.label)
            try:
                self._port = self.port_factory()
                self.bus.set_state(self.name, "live", self.label)
                while not self._stop.is_set():
                    raw = self._port.readline()
                    if not raw:
                        continue                      # read timeout; health check marks stale
                    t_rx = self.bus.clock.now()
                    line = raw.decode(errors="replace") if isinstance(raw, bytes) else str(raw)
                    self.raw_tail = (self.raw_tail + [line.rstrip()])[-50:]
                    d = parse_test03(line)
                    if d is None:
                        self.lines_bad += 1
                    else:
                        self.lines_ok += 1
                        self.bus.touch(self.name, t_rx)
                        publish_test03(self.bus, self.name, d, t_rx)
                    for fn in list(self.line_listeners):
                        fn(line, d, t_rx)
            except Exception as e:
                if self._stop.is_set():
                    break
                self.bus.set_state(self.name, "fault", f"{type(e).__name__}: {e}"[:120])
            finally:
                p, self._port = self._port, None
                if p is not None:
                    try:
                        p.close()
                    except Exception:
                        pass
            if self._stop.wait(2.0):
                break


def serial_port_factory(port: str, baud: int = 115200):
    def make():
        import serial  # pyserial
        return serial.Serial(port, baud, timeout=0.5)
    return make


def list_ports() -> list[str]:
    try:
        from serial.tools import list_ports as lp
        return [p.device for p in lp.comports()]
    except Exception:
        return []
