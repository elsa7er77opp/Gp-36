"""hub_sim.py - SOFTWARE SIMULATION of the ESP32 hub protocol, for laptop-side tests without hardware.

It speaks the same UDP protocol as hardware/firmware/esp32_devkit_hub and copies the fail-safe rule of
hub_logic.h (hub_decide). 2026-11-27: also copies the brake mode (decide_mode), the closed-loop speed controller
(SpeedCtl = hub_speed_tick + speed_pi_step) and the SPEED command; SPEED runs on a first-order wheel model with the
MATLAB design plant (matlab/control_v1/results/p4_pi_design.json: tau 0.0424 s, 0.889 m/s per duty) - ASSUMED plant. Results from this simulator are simulation evidence only: they do not show
real hardware timing, Wi-Fi behaviour or vehicle stopping (AGENTS.md: simulation != hardware evidence).
"""
from __future__ import annotations

import socket
import threading
import time

CMD_TIMEOUT_MS, LUNA_TIMEOUT_MS, LOCAL_STOP_CM, MAX_PWM = 300, 300, 50, 200
R_CMD_STOP, R_LINK_LOST, R_LUNA_STALE, R_LOCAL_RANGE, R_BOOT = 1, 2, 4, 8, 16
MOTOR_OFF, MOTOR_BRAKE, MOTOR_RUN = 0, 1, 2                      # hub_logic.h MotorMode
PI_KP, PI_KI, PI_TS, PI_UMAX = 0.06976, 6.976, 0.020, MAX_PWM / 255.0   # config.h
SPEED_MAX_MPS = 1.0                                              # hub_logic.h HUB_SPEED_CMD_MAX_MPS
PLANT_TAU_S, PLANT_GAIN_MPS_PER_DUTY = 0.042386, 0.888946        # p4_pi_design.json (ASSUMED small-car plant)


def decide(now_ms, have_cmd, last_cmd_ms, drive, left, right, have_luna, last_luna_ms, luna_cm, us_l, us_r):
    """Python copy of hub_decide() in hub_logic.h. Returns (left, right, reasons)."""
    r = 0
    if not have_cmd:
        r |= R_BOOT
    else:
        if now_ms - last_cmd_ms > CMD_TIMEOUT_MS:
            r |= R_LINK_LOST
        if not drive:
            r |= R_CMD_STOP
    if not have_luna or now_ms - last_luna_ms > LUNA_TIMEOUT_MS or luna_cm < 0:
        r |= R_LUNA_STALE
    if left > 0 or right > 0:
        if 0 <= luna_cm < LOCAL_STOP_CM or 0 <= us_l < LOCAL_STOP_CM or 0 <= us_r < LOCAL_STOP_CM:
            r |= R_LOCAL_RANGE
    if r:
        return 0, 0, r
    clamp = lambda v: max(-MAX_PWM, min(MAX_PWM, v))
    return clamp(left), clamp(right), 0


def decide_mode(now_ms, have_cmd, last_cmd_ms, drive, left, right, have_luna, last_luna_ms, luna_cm, us_l, us_r,
                init_pending=False, speed=False, tgt_l=0.0, tgt_r=0.0):
    """Python copy of the 2026-11-27 hub_decide(): returns dict(mode, left, right, reasons, speed_mode, tgt)."""
    fwd_l, fwd_r = (tgt_l, tgt_r) if speed else (left, right)
    l, r, reasons = decide(now_ms, have_cmd, last_cmd_ms, drive, 1 if fwd_l > 0 else (-1 if fwd_l < 0 else 0),
                           1 if fwd_r > 0 else (-1 if fwd_r < 0 else 0), have_luna, last_luna_ms, luna_cm, us_l, us_r)
    out = {"mode": MOTOR_RUN, "left": 0, "right": 0, "reasons": reasons, "speed_mode": False, "tgt": (0.0, 0.0)}
    if init_pending:
        out.update(mode=MOTOR_OFF, reasons=reasons | R_BOOT)
    elif reasons:
        out.update(mode=MOTOR_BRAKE)
    elif speed:
        out.update(speed_mode=True, tgt=(tgt_l, tgt_r))
    else:
        clamp = lambda v: max(-MAX_PWM, min(MAX_PWM, v))
        out.update(left=clamp(left), right=clamp(right))
    return out


def pi_step(integ, r, y, kp=PI_KP, ki=PI_KI, ts=PI_TS, umin=0.0, umax=PI_UMAX):
    """Python copy of speed_pi_step() (same as matlab/control_v1/pi_step.m). Returns (u, integ)."""
    e = r - y
    ic = integ + ki * ts * e
    u = kp * e + ic
    if u > umax:
        u = umax
        if e > 0:
            ic = integ
    elif u < umin:
        u = umin
        if e < 0:
            ic = integ
    return u, ic


class SpeedCtl:
    """Python copy of HubSpeedCtl / hub_speed_tick(): stop (or any non-speed decision) resets both integrators."""

    def __init__(self):
        self.integ, self.dir, self.pwm = [0.0, 0.0], [0, 0], [0, 0]

    def reset(self):
        self.integ, self.dir, self.pwm = [0.0, 0.0], [0, 0], [0, 0]

    def tick(self, m: dict, meas, pi_due: bool) -> dict:
        if m["mode"] != MOTOR_RUN or not m["speed_mode"]:
            self.reset()
            return m
        for i, t in enumerate(m["tgt"]):
            d = 1 if t > 0 else (-1 if t < 0 else 0)
            if d != self.dir[i]:
                self.integ[i], self.dir[i], self.pwm[i] = 0.0, d, 0
            if d == 0:
                self.pwm[i] = 0
                continue
            if pi_due:
                u, self.integ[i] = pi_step(self.integ[i], abs(t), meas[i])
                self.pwm[i] = d * max(0, min(MAX_PWM, int(u * 255.0 + 0.5)))
        m = dict(m)
        m["left"], m["right"] = self.pwm
        return m


class HubSim:
    def __init__(self, laptop_addr=("127.0.0.1", 5006), cmd_port=5005, luna_cm=300, clock_offset_us=123_456_789):
        self.laptop = laptop_addr
        self.cmd = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.cmd.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.cmd.bind(("127.0.0.1", cmd_port))
        self.cmd.settimeout(0.02)
        self.out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.luna_cm = luna_cm
        self.us = [250, -1]
        self.offset = clock_offset_us
        self.have_cmd, self.last_cmd_ms, self.drive, self.left, self.right, self.last_seq = False, 0, False, 0, 0, -1
        self.motor = (0, 0, R_BOOT)
        self.mode = MOTOR_BRAKE
        self.speed, self.tgt = False, (0.0, 0.0)
        self.ctl = SpeedCtl()
        self.wheel_mps = [0.0, 0.0]       # simulated wheel speed (first-order plant), SPEED mode only
        self._last_pi = time.monotonic()
        self.seq = 0
        self._stop = threading.Event()
        self._t = None

    def micros(self) -> int:
        return (time.perf_counter_ns() // 1000 + self.offset) % 2**32

    def millis(self) -> int:
        return time.perf_counter_ns() // 1_000_000

    def _loop(self):
        next_status = time.monotonic()
        while not self._stop.is_set():
            try:
                data, _ = self.cmd.recvfrom(256)
                rx = self.micros()
                p = data.decode().strip().split(",")
                if p[0] == "P":
                    self.out.sendto(f"Q,{p[1]},{p[2]},{rx},{self.micros()}".encode(), self.laptop)
                elif p[0] == "C" and len(p) == 6 and p[3] == "SPEED" and int(p[1]) > self.last_seq:
                    tl, tr = float(p[4]), float(p[5])
                    if abs(tl) <= SPEED_MAX_MPS and abs(tr) <= SPEED_MAX_MPS:     # NaN fails both tests
                        self.last_seq = int(p[1])
                        self.have_cmd, self.last_cmd_ms = True, self.millis()
                        self.drive, self.speed, self.tgt, self.left, self.right = True, True, (tl, tr), 0, 0
                elif p[0] == "C" and len(p) == 6 and int(p[1]) > self.last_seq:
                    self.last_seq = int(p[1])
                    self.have_cmd, self.last_cmd_ms = True, self.millis()
                    self.drive, self.left, self.right = p[3] == "DRIVE", int(p[4]), int(p[5])
                    self.speed, self.tgt = False, (0.0, 0.0)
            except socket.timeout:
                pass
            now = self.millis()
            m = decide_mode(now, self.have_cmd, self.last_cmd_ms, self.drive, self.left, self.right,
                            True, now, self.luna_cm, self.us[0], self.us[1], False, self.speed, *self.tgt)
            t = time.monotonic()
            pi_due = t - self._last_pi >= PI_TS
            if pi_due:
                dt, self._last_pi = t - self._last_pi, t
            m = self.ctl.tick(m, [abs(v) for v in self.wheel_mps], pi_due)
            if pi_due:                    # wheel model (simulation only): brake / coast -> decays to 0
                for i, pwm in enumerate((m["left"], m["right"])):
                    target = PLANT_GAIN_MPS_PER_DUTY * pwm / 255.0 if m["mode"] == MOTOR_RUN else 0.0
                    self.wheel_mps[i] += (target - self.wheel_mps[i]) * min(1.0, dt / PLANT_TAU_S)
            self.mode = m["mode"]
            self.motor = (m["left"], m["right"], m["reasons"])
            if time.monotonic() >= next_status:
                next_status += 0.02
                self.seq += 1
                l, r, reasons = self.motor
                cmd_age = now - self.last_cmd_ms if self.have_cmd else -1
                fields = [self.seq, self.micros(), reasons, l, r, self.luna_cm, 1000, 5, self.us[0], self.us[1],
                          30, 30, 0, 0, 7600, cmd_age, max(self.last_seq, 0), 0, -55]
                self.out.sendto(("S," + ",".join(map(str, fields))).encode(), self.laptop)
                if self.seq % 5 == 0:   # 10 IMU samples of a flat, still vehicle (1 g on z)
                    t = self.micros()
                    vals = []
                    for k in range(10):
                        vals += [t + k * 5000, 0, 0, 4096, 0, 0, 0, 0, 0, 4096, 0, 0, 0]
                    self.out.sendto(("I," + str(self.seq // 5) + ",10," + ",".join(map(str, vals))).encode(), self.laptop)

    def start(self):
        self._t = threading.Thread(target=self._loop, daemon=True)
        self._t.start()
        return self

    def close(self):
        self._stop.set()
        if self._t:
            self._t.join(timeout=1)
        self.cmd.close()
        self.out.close()
