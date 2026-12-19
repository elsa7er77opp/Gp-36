"""Hub status in words: battery percent, STOP reason bits and IMU MISSING tracking. No Qt here.

Copies of the hub firmware (hardware/firmware/esp32_devkit_hub, read-only for this program):
  battPercent() in esp32_devkit_hub.ino - 2S pack, per-cell volts mapped linearly between the table points below.
      Same integer arithmetic as the firmware (packMv / 2, truncating division), so the OLED and this program agree.
      APPROXIMATE: a generic Li-ion curve, measured under load.
  Reason bits in hub_logic.h (REASON_*), same as hardware/laptop/hub_link.py REASONS.
Display only: nothing here stops the pod or changes a safety threshold.
"""
from __future__ import annotations

CELL_MV = (3300, 3600, 3700, 3750, 3800, 3900, 4000, 4100, 4200)    # esp32_devkit_hub.ino battPercent() cellMv[]
CELL_PCT = (0, 5, 12, 25, 40, 65, 80, 90, 100)                       # esp32_devkit_hub.ino battPercent() pct[]
PACK_MIN_MV = 5500          # below this: switch OFF / USB back-feed (same 5500 mV test as drawOled())
WARN_PCT = 20               # display colour only (station_update prompt 2026-12-18 A)
ALERT_PCT = 10

REASON_WORDS = (            # hub_logic.h bits
    (0x01, "laptop STOP / no DRIVE"),
    (0x02, "link lost"),
    (0x04, "TF-Luna not connected"),
    (0x08, "something closer than 50 cm"),
    (0x10, "no command yet"),
)


def batt_percent(pack_mv: int) -> int:
    """Python copy of battPercent(uint16_t packMv) in esp32_devkit_hub.ino."""
    c = int(pack_mv) // 2
    if c <= CELL_MV[0]:
        return 0
    for i in range(1, len(CELL_MV)):
        if c <= CELL_MV[i]:
            return CELL_PCT[i - 1] + (c - CELL_MV[i - 1]) * (CELL_PCT[i] - CELL_PCT[i - 1]) // (CELL_MV[i] - CELL_MV[i - 1])
    return 100


def battery_view(vbat_v: float | None) -> dict:
    """{'text', 'volts', 'pct', 'level'}; level: none | normal | warn | alert. '-' for no hub or < 5.5 V."""
    if vbat_v is None or vbat_v != vbat_v or vbat_v * 1000.0 < PACK_MIN_MV:
        return {"text": "-", "volts": None, "pct": None, "level": "none"}
    p = batt_percent(int(round(vbat_v * 1000.0)))
    level = "alert" if p < ALERT_PCT else ("warn" if p < WARN_PCT else "normal")
    return {"text": f"{vbat_v:.1f} V  {p} %", "volts": vbat_v, "pct": p, "level": level}


def reason_words(bits: int | None) -> list[str]:
    if not bits:
        return []
    bits = int(bits)                          # the bus stores numbers as float
    out = [w for b, w in REASON_WORDS if bits & b]
    unknown = bits & ~sum(b for b, _ in REASON_WORDS)
    if unknown:
        out.append(f"unknown bits 0x{unknown:02X}")
    return out


def hub_state_text(bits: int | None) -> str:
    """'STOP: TF-Luna not connected, no command yet' / 'DRIVE allowed by the hub' / '-' (no status yet)."""
    if bits is None:
        return "-"
    words = reason_words(bits)
    return "STOP: " + ", ".join(words) if words else "DRIVE allowed by the hub"


class ImuWatch:
    """Per IMU side: MISSING on the first missing sample (INT16_MIN in the I packet -> None), 'back' after
    `back_after` good samples in a row (so a flickering IMU gives one event pair, not hundreds). Every change goes to
    the bus event list with the session time."""

    def __init__(self, bus, source: str = "hub", sides=("L", "R"), back_after: int = 20):
        self.bus = bus
        self.source = source
        self.back_after = back_after
        self.state = {s: {"missing": None, "since": None, "good_run": 0, "drops": 0, "last": None} for s in sides}

    def sample(self, side: str, missing: bool, t: float) -> None:
        st = self.state[side]
        st["last"] = t                         # time of the newest sample, missing or not (UI: 'no samples')
        if missing:
            st["good_run"] = 0
            if st["missing"] is not True:
                st["missing"], st["since"] = True, t
                st["drops"] += 1
                self.bus.event(self.source, f"IMU {side} MISSING", t)
            return
        if st["missing"] is None:              # first sample ever, IMU present: no event
            st["missing"], st["since"] = False, t
            return
        if st["missing"]:
            st["good_run"] += 1
            if st["good_run"] >= self.back_after:
                self.bus.event(self.source, f"IMU {side} back (missing {t - st['since']:.1f} s)", t)
                st["missing"], st["since"], st["good_run"] = False, t, 0

    def snapshot(self) -> dict:
        return {s: {"missing": v["missing"], "since": v["since"], "drops": v["drops"], "last": v["last"]}
                for s, v in self.state.items()}
