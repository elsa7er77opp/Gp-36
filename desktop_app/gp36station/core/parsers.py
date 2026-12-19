"""Parsers for the text the bench boards send. Bad, partial or missing lines never raise; they return None
(whole line unusable) or None per field (that part missing).

test03_all_sensors (hardware/bench_tests/test03_all_sensors/test03_all_sensors.ino, Serial.printf):
  [<ms> ms] US L <l> R <r> cm | ENC L <cl> (<sl>) R <cr> (<sr>)
      then for each MPU address: " | 0x68 who 0x68 a <ax> <ay> <az> g, w <gx> <gy> <gz> deg/s"  or  " | 0x69 --"
  readCm() gives -1.0 when there is no echo: that is reported as missing (None), never as a distance.

test05_esp32cam_tune /stat (one text line):
  "<fps> fps | <kB/s> kB/s | <kB> kB per frame | <size> q<q> | <rssi> dBm"
"""
from __future__ import annotations

import re

_NUM = r"(-?\d+(?:\.\d+)?|--|nan|-?inf)"
_BASE = re.compile(r"^\[(\d+) ms\] US L " + _NUM + r" R " + _NUM + r" cm \| ENC L (\d+|--) \((\d|-)\) R (\d+|--) \((\d|-)\)")
_IMU_OK = re.compile(r"^0x([0-9A-Fa-f]{2}) who 0x([0-9A-Fa-f]{2}) a (\S+) (\S+) (\S+) g, w (\S+) (\S+) (\S+) deg/s$")
_IMU_MISSING = re.compile(r"^0x([0-9A-Fa-f]{2}) --$")
IMU_ADDRS = ("68", "69")
IMU_KEYS = ("ax", "ay", "az", "gx", "gy", "gz")


def _f(s: str) -> float | None:
    if s in ("--", "nan", "inf", "-inf"):
        return None
    try:
        v = float(s)
    except ValueError:
        return None
    return v if v == v else None


def _dist(s: str) -> float | None:
    v = _f(s)
    return None if v is None or v < 0 else v       # -1.0 = no echo -> missing


def parse_test03(line: str) -> dict | None:
    """Returns {t_ms, us_l, us_r, enc_l, enc_r, lvl_l, lvl_r, imu: {"68": {...}|None, "69": ...}} or None."""
    if not isinstance(line, str):
        return None
    line = line.strip()
    m = _BASE.match(line)
    if not m:
        return None
    out = {
        "t_ms": int(m.group(1)),
        "us_l": _dist(m.group(2)), "us_r": _dist(m.group(3)),
        "enc_l": None if m.group(4) == "--" else int(m.group(4)),
        "lvl_l": None if m.group(5) == "-" else int(m.group(5)),
        "enc_r": None if m.group(6) == "--" else int(m.group(6)),
        "lvl_r": None if m.group(7) == "-" else int(m.group(7)),
        "imu": {a: None for a in IMU_ADDRS},
    }
    rest = line[m.end():]
    for seg in rest.split(" | ")[1:] if rest.startswith(" | ") else []:
        seg = seg.strip()
        ok = _IMU_OK.match(seg)
        if ok:
            vals = [_f(v) for v in ok.groups()[2:]]
            if all(v is not None for v in vals):
                out["imu"][ok.group(1).lower()] = dict(zip(IMU_KEYS, vals), who=ok.group(2).lower())
            continue
        # "0x69 --" and anything unreadable leave that IMU as None (missing)
    return out


_STAT = re.compile(r"^\s*([\d.]+) fps \| ([\d.]+) kB/s \| ([\d.]+) kB per frame \| (\w+) q(\d+) \| (-?\d+) dBm\s*$")


def parse_cam_stat(text: str) -> dict | None:
    if not isinstance(text, str):
        return None
    m = _STAT.match(text)
    if not m:
        return None
    return {"fps": float(m.group(1)), "kbs": float(m.group(2)), "kb_frame": float(m.group(3)),
            "size": m.group(4), "q": int(m.group(5)), "rssi": int(m.group(6))}


CAM_SIZES = {"qvga": (320, 240), "cif": (400, 296), "hvga": (480, 320), "vga": (640, 480)}
