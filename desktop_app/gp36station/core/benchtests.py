"""Guided bench tests: statistics and the test definitions. Pure Python, no Qt (tested against numpy).

Definitions used everywhere (written into every CSV and PDF):
- mean   = arithmetic mean of the valid samples
- spread = sample standard deviation (n - 1) of the valid samples; range (max - min) is given too
- error  = mean - reference;  abs error = |error|
- missing samples (no echo, '--') are counted, never averaged in.
"""
from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

A4_LIMIT_CM = 6.0      # PROJECT_PLAN.md A4: absolute distance error <= 6 cm within the approved measurement range


def stats(values: list) -> dict:
    v = [float(x) for x in values if x is not None and math.isfinite(float(x))]
    n = len(v)
    missing = len(values) - n
    if n == 0:
        return {"n": 0, "missing": missing, "mean": None, "sd": None, "min": None, "max": None, "range": None,
                "median": None}
    m = sum(v) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1)) if n > 1 else 0.0
    s = sorted(v)
    med = s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
    return {"n": n, "missing": missing, "mean": m, "sd": sd, "min": s[0], "max": s[-1], "range": s[-1] - s[0],
            "median": med}


def iqr(values: list) -> float | None:
    v = sorted(float(x) for x in values if x is not None)
    if len(v) < 2:
        return None

    def q(p):
        k = (len(v) - 1) * p
        lo, hi = int(math.floor(k)), int(math.ceil(k))
        return v[lo] + (v[hi] - v[lo]) * (k - lo)
    return q(0.75) - q(0.25)


def tape_result(samples: list, ref_cm: float, limit_cm: float | None = A4_LIMIT_CM) -> dict:
    s = stats(samples)
    err = None if s["mean"] is None else s["mean"] - ref_cm
    within = None if err is None or limit_cm is None else abs(err) <= limit_cm
    return {**s, "ref": ref_cm, "error": err, "abs_error": None if err is None else abs(err), "limit": limit_cm,
            "within_limit": within}


def tilt_deg(ax: float, ay: float, az: float) -> tuple[float, float]:
    """(pitch, roll) in degrees from gravity. pitch about y, roll about x (sensor axes as printed)."""
    pitch = math.degrees(math.atan2(-ax, math.sqrt(ay * ay + az * az)))
    roll = math.degrees(math.atan2(ay, az))
    return pitch, roll


def zero_offset_result(samples: dict, limits: dict | None = None) -> dict:
    """samples: {"ax": [...], ...} for one IMU lying flat and still. Expected a = (0, 0, +1 g), w = 0."""
    expect = {"ax": 0.0, "ay": 0.0, "az": 1.0, "gx": 0.0, "gy": 0.0, "gz": 0.0}
    out = {}
    for k, e in expect.items():
        s = stats(samples.get(k, []))
        off = None if s["mean"] is None else s["mean"] - e
        lim = (limits or {}).get(k)
        out[k] = {**s, "expected": e, "offset": off, "limit": lim,
                  "within_limit": None if off is None or lim is None else abs(off) <= lim}
    return out


def tilt_result(ax: list, ay: list, az: list, ref_deg: float, axis: str = "pitch", limit_deg: float | None = None):
    angles = []
    for a, b, c in zip(ax, ay, az):
        if None in (a, b, c):
            angles.append(None)
            continue
        p, r = tilt_deg(a, b, c)
        angles.append(p if axis == "pitch" else r)
    s = stats(angles)
    err = None if s["mean"] is None else s["mean"] - ref_deg
    return {**s, "ref": ref_deg, "axis": axis, "error": err, "abs_error": None if err is None else abs(err),
            "limit": limit_deg, "within_limit": None if err is None or limit_deg is None else abs(err) <= limit_deg}


def encoder_result(start: int | None, end: int | None, turns: float, expected: float | None = None,
                   limit: float | None = None) -> dict:
    if start is None or end is None or turns <= 0:
        return {"delta": None, "per_turn": None, "expected": expected, "error": None, "limit": limit,
                "within_limit": None, "turns": turns}
    delta = end - start
    per = delta / turns
    err = None if expected is None else per - expected
    return {"delta": delta, "per_turn": per, "turns": turns, "expected": expected, "error": err, "limit": limit,
            "within_limit": None if err is None or limit is None else abs(err) <= limit}


def delay_result(pairs: list) -> dict:
    """pairs = [(screen_clock_ms, clock_seen_in_camera_picture_ms)]; delay = screen - seen."""
    d = [float(a) - float(b) for a, b in pairs if a is not None and b is not None]
    s = stats(d)
    return {**s, "iqr": iqr(d), "delays": d}


@dataclass
class Step:
    key: str
    text: str
    channel: str | None = None       # bus channel sampled in this step
    ref: float | None = None
    seconds: float = 5.0


@dataclass
class TestRun:
    kind: str
    title: str
    steps: list = field(default_factory=list)
    samples: dict = field(default_factory=dict)       # step key -> [(t_rx, value)]
    results: dict = field(default_factory=dict)       # step key -> result dict
    simulated: bool = False
    limits: dict = field(default_factory=dict)
    started: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))


def tape_steps(source: str = "serial", distances=(20, 50, 100), sides=("l", "r")) -> list:
    name = {"l": "LEFT", "r": "RIGHT"}
    return [Step(f"{s}_{d}", f"Put a flat target {d} cm in front of the {name[s]} HC-SR04 (tape from the sensor "
                 f"face). Keep still, then press Sample.", f"{source}.us_{s}", float(d))
            for s in sides for d in distances]


def write_csv(path: Path, run: TestRun, summary_rows: list, header: list) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["# GP36 Station guided test", run.title])
        w.writerow(["# started", run.started])
        w.writerow(["# data", "SIMULATED (demo sources, not a hardware result)" if run.simulated else "live sources"])
        w.writerow(["# definitions", "mean of valid samples; spread = sample SD (n-1); error = mean - reference; "
                                     "missing samples counted, not averaged"])
        w.writerow([])
        w.writerow(header)
        for r in summary_rows:
            w.writerow(r)
        w.writerow([])
        w.writerow(["step", "t_rx_s", "value"])
        for key, pts in run.samples.items():
            for t, v in pts:
                w.writerow([key, f"{t:.4f}", "" if v is None else f"{v:.6g}"])
