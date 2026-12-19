"""hub_link.py - laptop side of the GP36 ESP32 DevKit hub link (UDP).

Receives status (S), IMU (I) and time-sync reply (Q) packets from the hub, keeps the latest values with
laptop receive times, estimates the ESP32 clock offset, and sends a command heartbeat (C) and pings (P).

SAFE DEFAULT: the heartbeat always sends STOP unless the caller explicitly sets a DRIVE command.
Driving the vehicle is a hardware action and needs Ahmed's approval (AGENTS.md).

Protocol (one text line per UDP datagram):
  laptop -> hub (port 5005):  C,<seq>,<laptop_ms>,<STOP|DRIVE>,<left>,<right>     P,<seq>,<laptop_us>
                              C,<seq>,<laptop_ms>,SPEED,<left_mps>,<right_mps>   (added 2026-11-27, closed loop)
  hub -> laptop (port 5006):  S,... (see FIELDS_S)   I,<seq>,<n>,n x 13 values   Q,<seq>,<laptop_us>,<esp_rx_us>,<esp_tx_us>
"""
from __future__ import annotations

import argparse
import csv
import socket
import threading
import time
from dataclasses import dataclass, field

CMD_PORT = 5005
DATA_PORT = 5006
ACC_LSB_PER_G = 4096.0      # MPU6050 at +-8 g (firmware config)
GYRO_LSB_PER_DPS = 65.5     # MPU6050 at +-500 dps
MISSING = -32768            # INT16_MIN marks a missing IMU reading

FIELDS_S = ["seq", "t_us", "reasons", "mot_l", "mot_r", "luna_cm", "luna_amp", "luna_age_ms",
            "us_l_cm", "us_r_cm", "us_l_age_ms", "us_r_age_ms", "enc_l", "enc_r", "vbat_mv",
            "cmd_age_ms", "last_cmd_seq", "luna_bad", "rssi"]
REASONS = {1: "CMD_STOP", 2: "LINK_LOST", 4: "LUNA_STALE", 8: "LOCAL_RANGE", 16: "BOOT"}


def reason_names(bits: int) -> list[str]:
    return [name for bit, name in REASONS.items() if bits & bit]


def parse_status(line: str) -> dict | None:
    parts = line.strip().split(",")
    if not parts or parts[0] != "S" or len(parts) != len(FIELDS_S) + 1:
        return None
    try:
        return {k: int(v) for k, v in zip(FIELDS_S, parts[1:])}
    except ValueError:
        return None


def parse_imu(line: str) -> list[dict] | None:
    """Returns one dict per sample: t_us, then acc in g and gyro in dps for left (L) and right (R) IMU (None if missing)."""
    parts = line.strip().split(",")
    if len(parts) < 3 or parts[0] != "I":
        return None
    try:
        n = int(parts[2])
        vals = [int(v) for v in parts[3:]]
    except ValueError:
        return None
    if len(vals) != n * 13:
        return None
    out = []
    for j in range(n):
        row = vals[j * 13:(j + 1) * 13]
        s = {"seq": int(parts[1]), "t_us": row[0]}
        for side, base in (("L", 1), ("R", 7)):
            raw = row[base:base + 6]
            if MISSING in raw:
                s.update({f"{k}{side}": None for k in ("ax", "ay", "az", "gx", "gy", "gz")})
            else:
                for k, v in zip(("ax", "ay", "az"), raw[:3]):
                    s[f"{k}{side}"] = v / ACC_LSB_PER_G
                for k, v in zip(("gx", "gy", "gz"), raw[3:]):
                    s[f"{k}{side}"] = v / GYRO_LSB_PER_DPS
        out.append(s)
    return out


class ClockSync:
    """NTP-style offset between the ESP32 micros() clock and the laptop clock (both in us).

    offset_us = esp_time - laptop_time, estimated from the ping with the smallest round trip among recent pings.
    The ESP32 micros() wraps every 2^32 us (~71.6 min); it is unwrapped here.
    """

    def __init__(self, keep: int = 20):
        self.keep = keep
        self.samples: list[tuple[int, int]] = []   # (rtt_us, offset_us)
        self._last_raw = None
        self._wraps = 0

    def unwrap(self, esp_us: int) -> int:
        if self._last_raw is not None and esp_us < self._last_raw and self._last_raw - esp_us > 2**31:
            self._wraps += 1
        self._last_raw = esp_us
        return esp_us + self._wraps * 2**32

    def add(self, t0_laptop_us: int, esp_rx_us: int, esp_tx_us: int, t3_laptop_us: int) -> None:
        rx, tx = self.unwrap(esp_rx_us), self.unwrap(esp_tx_us)
        rtt = (t3_laptop_us - t0_laptop_us) - (tx - rx)
        offset = ((rx - t0_laptop_us) + (tx - t3_laptop_us)) // 2
        self.samples.append((rtt, offset))
        self.samples = self.samples[-self.keep:]

    @property
    def offset_us(self) -> int | None:
        return min(self.samples)[1] if self.samples else None

    @property
    def best_rtt_us(self) -> int | None:
        return min(self.samples)[0] if self.samples else None

    def to_unwrapped(self, esp_us: int) -> int | None:
        """Raw 32-bit ESP micros() (e.g. t_us of S/I packets) -> the unwrapped timeline used by offset_us.

        Picks the multiple of 2^32 nearest the latest ping reply; does not change the wrap state, so readings
        just before or after a wrap and out of order are fine. Valid while the reading is within +-2^31 us
        (~35.8 min) of the latest ping reply. Returns None before the first ping reply.
        """
        if self._last_raw is None:
            return None
        ref = self._last_raw + self._wraps * 2**32
        return esp_us + ((ref - esp_us + 2**31) // 2**32) * 2**32

    def esp_to_laptop_us(self, esp_us: int) -> int | None:
        off = self.offset_us
        u = self.to_unwrapped(esp_us)
        return None if off is None or u is None else u - off


@dataclass
class HubState:
    status: dict | None = None
    status_rx_ns: int = 0           # laptop monotonic receive time (time.perf_counter_ns)
    imu: list = field(default_factory=list)
    packets: int = 0
    bad_packets: int = 0


def now_us() -> int:
    return time.perf_counter_ns() // 1000


class HubLink:
    def __init__(self, esp_ip: str, cmd_port: int = CMD_PORT, data_port: int = DATA_PORT,
                 heartbeat_hz: float = 20.0, ping_hz: float = 2.0, bind_ip: str = "0.0.0.0",
                 imu_keep: int = 4000, log_path: str | None = None,
                 drive_lease_s: float | None = None):
        # Command lease (2026-11-22): if set, a DRIVE command expires unless the caller refreshes it with
        # set_drive() within drive_lease_s; the heartbeat then latches STOP. None = old behaviour (no expiry).
        self.drive_lease_s = drive_lease_s
        self._cmd_t = time.monotonic()
        self.esp = (esp_ip, cmd_port)
        self.rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.rx.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.rx.bind((bind_ip, data_port))
        self.rx.settimeout(0.1)
        self.tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.heartbeat_dt = 1.0 / heartbeat_hz
        self.ping_dt = 1.0 / ping_hz
        self.imu_keep = imu_keep
        self.state = HubState()
        self.sync = ClockSync()
        self._lock = threading.Lock()
        self._cmd = ("STOP", 0, 0)
        # Sequence starts from wall time so a restarted laptop program is never mistaken for old packets.
        self._seq = int(time.time() * 1000) % (2**31)
        self._ping_seq = 0
        self._pings: dict[int, int] = {}
        self._stop = threading.Event()
        self._threads = []
        self._log = None
        if log_path:
            f = open(log_path, "w", newline="")
            self._log = (f, csv.writer(f))
            self._log[1].writerow(["laptop_rx_us"] + FIELDS_S)

    # ----- commands -----
    def set_stop(self) -> None:
        with self._lock:
            self._cmd = ("STOP", 0, 0)
            self._cmd_t = time.monotonic()

    def set_drive(self, left: int, right: int) -> None:
        """Only call when Ahmed has approved driving (hardware action)."""
        left, right = max(-255, min(255, int(left))), max(-255, min(255, int(right)))
        with self._lock:
            self._cmd = ("DRIVE", left, right)
            self._cmd_t = time.monotonic()

    def set_speed(self, left_mps: float, right_mps: float) -> None:
        """Closed-loop target wheel speeds in m/s (hub firmware 2026-11-27). Same lease as DRIVE.
        Only call when Ahmed has approved driving (hardware action)."""
        lim = 1.0                                        # firmware HUB_SPEED_CMD_MAX_MPS (PDS R10)
        left_mps = max(-lim, min(lim, float(left_mps)))
        right_mps = max(-lim, min(lim, float(right_mps)))
        if left_mps != left_mps or right_mps != right_mps:   # NaN -> STOP
            self.set_stop()
            return
        with self._lock:
            self._cmd = ("SPEED", f"{left_mps:.3f}", f"{right_mps:.3f}")
            self._cmd_t = time.monotonic()

    def _send(self, text: str) -> None:
        self.tx.sendto(text.encode(), self.esp)

    def _heartbeat_loop(self) -> None:
        next_ping = time.monotonic()
        while not self._stop.is_set():
            with self._lock:
                if (self.drive_lease_s is not None and self._cmd[0] in ("DRIVE", "SPEED")
                        and time.monotonic() - self._cmd_t > self.drive_lease_s):
                    self._cmd = ("STOP", 0, 0)          # lease expired: latch STOP until set_drive() again
                mode, left, right = self._cmd
                self._seq += 1
                seq = self._seq
            self._send(f"C,{seq},{int(time.time() * 1000)},{mode},{left},{right}")
            if time.monotonic() >= next_ping:
                self._ping_seq += 1
                t0 = now_us()
                self._pings[self._ping_seq] = t0
                self._send(f"P,{self._ping_seq},{t0}")
                next_ping += self.ping_dt
            self._stop.wait(self.heartbeat_dt)

    # ----- receive -----
    def _rx_loop(self) -> None:
        while not self._stop.is_set():
            try:
                data, _ = self.rx.recvfrom(2048)
            except socket.timeout:
                continue
            except OSError:
                break
            t_rx = now_us()
            line = data.decode(errors="replace")
            self.handle_line(line, t_rx)

    def handle_line(self, line: str, t_rx_us: int) -> None:
        kind = line[:1]
        with self._lock:
            self.state.packets += 1
            if kind == "S":
                s = parse_status(line)
                if s is None:
                    self.state.bad_packets += 1
                    return
                self.state.status = s
                self.state.status_rx_ns = t_rx_us * 1000
                if self._log:
                    self._log[1].writerow([t_rx_us] + [s[k] for k in FIELDS_S])
            elif kind == "I":
                samples = parse_imu(line)
                if samples is None:
                    self.state.bad_packets += 1
                    return
                self.state.imu.extend(samples)
                del self.state.imu[:-self.imu_keep]
            elif kind == "Q":
                p = line.strip().split(",")
                try:
                    seq, t0, rx, tx = int(p[1]), int(p[2]), int(p[3]), int(p[4])
                except (IndexError, ValueError):
                    self.state.bad_packets += 1
                    return
                if self._pings.pop(seq, None) == t0:
                    self.sync.add(t0, rx, tx, t_rx_us)
            else:
                self.state.bad_packets += 1

    # ----- queries -----
    def status_age_s(self) -> float | None:
        with self._lock:
            if self.state.status is None:
                return None
            return (time.perf_counter_ns() - self.state.status_rx_ns) / 1e9

    def latest(self) -> dict | None:
        with self._lock:
            return None if self.state.status is None else dict(self.state.status)

    def start(self) -> "HubLink":
        for target in (self._rx_loop, self._heartbeat_loop):
            t = threading.Thread(target=target, daemon=True)
            t.start()
            self._threads.append(t)
        return self

    def close(self) -> None:
        self.set_stop()
        self._send(f"C,{self._seq + 1},{int(time.time() * 1000)},STOP,0,0")   # last word is always STOP
        self._stop.set()
        for t in self._threads:
            t.join(timeout=1)
        self.rx.close()
        self.tx.close()
        if self._log:
            self._log[0].close()


def main() -> None:
    ap = argparse.ArgumentParser(description="Monitor the GP36 ESP32 hub. Sends STOP heartbeats only.")
    ap.add_argument("--esp-ip", required=True)
    ap.add_argument("--seconds", type=float, default=30)
    ap.add_argument("--log", default=None, help="CSV file for status packets")
    a = ap.parse_args()
    link = HubLink(a.esp_ip, log_path=a.log).start()
    t_end = time.monotonic() + a.seconds
    try:
        while time.monotonic() < t_end:
            time.sleep(1)
            s, age = link.latest(), link.status_age_s()
            if s is None:
                print("no status yet")
                continue
            print(f"age {age * 1000:.0f} ms | stop={reason_names(s['reasons'])} | luna {s['luna_cm']} cm "
                  f"| US L {s['us_l_cm']} R {s['us_r_cm']} | vbat {s['vbat_mv']} mV | rtt {link.sync.best_rtt_us} us "
                  f"| packets {link.state.packets} bad {link.state.bad_packets}")
    finally:
        link.close()


if __name__ == "__main__":
    main()
