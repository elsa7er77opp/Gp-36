"""--demo sources, all marked SIMULATED: HubSim (existing hardware/laptop/hub_sim.py) on localhost UDP, a fake serial
feed in the exact test03_all_sensors text format, and the fake MJPEG camera process."""
from __future__ import annotations

import math
import random
import subprocess
import sys
import threading
import time
from pathlib import Path


class FakeTest03Port:
    """Object with readline() that produces test03 lines about every 0.2 s (like the sketch's two 60 ms pings +
    I2C reads). Values: left/right distance waves, encoders counting, IMU 0x68 present, 0x69 sometimes missing,
    one bad line now and then (to exercise the parsers)."""

    def __init__(self, period_s: float = 0.2, seed: int = 36, fail_after_s: float | None = None):
        self.period = period_s
        self.rng = random.Random(seed)
        self.t0 = time.monotonic()
        self.next_t = self.t0
        self.enc_l = self.enc_r = 0
        self.n = 0
        self.fail_after_s = fail_after_s
        self.closed = False

    def readline(self) -> bytes:
        if self.closed:
            raise OSError("port closed")
        now = time.monotonic()
        if self.fail_after_s is not None and now - self.t0 > self.fail_after_s:
            raise OSError("simulated cable pulled")
        wait = self.next_t - now
        if wait > 0:
            time.sleep(wait)
        self.next_t += self.period
        self.n += 1
        t = time.monotonic() - self.t0
        ms = int(t * 1000)
        r = self.rng
        if self.n % 97 == 0:
            return b"Guru Meditation Error: Core 1 panic'ed (garbled\r\n"     # bad line
        if self.n % 53 == 0:
            return f"[{ms} ms] US L 12".encode() + b"\r\n"                     # partial line
        us_l = 60 + 40 * math.sin(t * 0.4) + r.gauss(0, 0.4)
        us_r = -1.0 if self.n % 41 == 0 else 75 + 30 * math.sin(t * 0.3 + 1) + r.gauss(0, 0.4)
        self.enc_l += r.choice((0, 1, 1, 2))
        self.enc_r += r.choice((0, 1, 1, 2))
        tilt = math.radians(4 * math.sin(t * 0.25))
        line = (f"[{ms} ms] US L {us_l:.1f} R {us_r:.1f} cm | ENC L {self.enc_l} ({self.n % 2}) "
                f"R {self.enc_r} ({(self.n + 1) % 2})")
        ax, az = math.sin(tilt), math.cos(tilt)
        line += (f" | 0x68 who 0x68 a {ax + r.gauss(0, .01):.2f} {r.gauss(0, .01):.2f} {az + r.gauss(0, .01):.2f} g,"
                 f" w {r.gauss(0, .3):.1f} {r.gauss(0, .3):.1f} {r.gauss(0, .3):.1f} deg/s")
        if (self.n // 25) % 4 == 3:
            line += " | 0x69 --"
        else:
            line += (f" | 0x69 who 0x68 a {-ax + r.gauss(0, .01):.2f} {r.gauss(0, .01):.2f} "
                     f"{az + r.gauss(0, .01):.2f} g, w {r.gauss(0, .3):.1f} {r.gauss(0, .3):.1f} "
                     f"{r.gauss(0, .3):.1f} deg/s")
        return (line + "\r\n").encode()

    def close(self):
        self.closed = True


def demo_vbat_mv(t: float, period_s: float = 300.0) -> int:
    """SIMULATED 2S pack: 8.4 V -> 6.6 V in a straight line over period_s, then full again."""
    return int(round(8400 - 1800 * ((t % period_s) / period_s)))


def demo_luna_ok(t: float) -> bool:
    """SIMULATED TF-Luna: answers 12 s, then silent 8 s (hub reason 0x04 comes and goes)."""
    return (t % 20.0) < 12.0


def demo_imu_l_missing(t: float) -> bool:
    """SIMULATED left MPU drop: missing 4 s of every 30 s (like the bench MPU 0x68 that sometimes drops)."""
    return (t % 30.0) >= 26.0


class DemoHubOut:
    """Wraps HubSim's send socket (hardware/laptop/hub_sim.py is read-only for this program) so the demo shows the
    2026-12-18 hub parts: vbat_mV in the 2S range, the TF-Luna reason bit and a missing left IMU (INT16_MIN).
    The reason bits still come from HubSim's own copy of hub_decide(): only its TF-Luna input is switched."""

    def __init__(self, sim, sock):
        self.sim = sim
        self.sock = sock
        self.t0 = time.monotonic()

    def sendto(self, data: bytes, addr):
        t = time.monotonic() - self.t0
        if data.startswith(b"S,"):
            parts = data.split(b",")
            parts[15] = str(demo_vbat_mv(t)).encode()            # S field 15 = vbat_mv (hub_link.FIELDS_S)
            data = b",".join(parts)
            self.sim.luna_cm = 300 if demo_luna_ok(t) else -1     # read by HubSim's decide() on its next loop
        elif data.startswith(b"I,") and demo_imu_l_missing(t):
            parts = data.split(b",")
            n = int(parts[2])
            for j in range(n):                                    # row: t, left 6 values, right 6 values
                base = 3 + j * 13 + 1
                parts[base:base + 6] = [b"-32768"] * 6
            data = b",".join(parts)
        return self.sock.sendto(data, addr)

    def close(self):
        self.sock.close()


def start_hub_sim(project_root: Path, data_port: int = 5006, cmd_port: int = 5005):
    from hub_sim import HubSim       # hardware/laptop is on sys.path (paths.add_project_to_path)
    sim = HubSim(laptop_addr=("127.0.0.1", data_port), cmd_port=cmd_port)
    sim.out = DemoHubOut(sim, sim.out)
    return sim.start()


def obstacle_picture(project_root: Path) -> str | None:
    p = project_root / "venv" / "Lib" / "site-packages" / "ultralytics" / "assets" / "bus.jpg"
    return str(p) if p.is_file() else None


def start_fake_camera_process(port: int, project_root: Path | None, fps: float = 15.0) -> subprocess.Popen:
    """Separate process. In the frozen exe the exe itself is started with --fake-camera."""
    if getattr(sys, "frozen", False):
        cmd = [sys.executable, "--fake-camera", "--port", str(port), "--fps", str(fps)]
    else:
        cmd = [sys.executable, "-m", "gp36station.sources.fake_camera", "--port", str(port), "--fps", str(fps)]
    obs = obstacle_picture(project_root) if project_root else None
    if obs:
        cmd += ["--obstacle", obs]
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    cwd = str(Path(__file__).resolve().parents[2]) if not getattr(sys, "frozen", False) else None
    return subprocess.Popen(cmd, cwd=cwd, creationflags=flags, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def wait_port(port: int, timeout_s: float = 10.0) -> bool:
    import socket
    end = time.monotonic() + timeout_s
    while time.monotonic() < end:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.3):
                return True
        except OSError:
            time.sleep(0.1)
    return False
