"""Draws wiring_diagram_v3.png for WIRING_v3_2026-11-26.md (block diagram, PROVISIONAL, nothing wired)."""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = os.path.dirname(os.path.abspath(__file__))
INK, MUTED, POWER, SIG, SAFE = "#222222", "#666666", "#b3261e", "#1f5fa8", "#2e7d32"

fig, ax = plt.subplots(figsize=(14, 8.2), dpi=130)
ax.set_xlim(0, 140)
ax.set_ylim(0, 82)
ax.axis("off")


def box(x, y, w, h, text, edge=INK, fs=8.5, fill="white"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", fc=fill, ec=edge, lw=1.3))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=INK)


def line(pts, c=INK, lw=1.6, ls="-"):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=c, lw=lw, ls=ls, solid_capstyle="round")


def label(x, y, t, c=MUTED, fs=7.5, ha="left"):
    ax.text(x, y, t, fontsize=fs, color=c, ha=ha, va="center")


# pod outline
ax.add_patch(FancyBboxPatch((2, 6), 92, 70, boxstyle="round,pad=0.5,rounding_size=2", fc="#fafafa", ec=MUTED, lw=1, ls="--"))
label(4, 74, "POD (self-powered)", INK, 10)
ax.add_patch(FancyBboxPatch((104, 6), 34, 70, boxstyle="round,pad=0.5,rounding_size=2", fc="#fafafa", ec=MUTED, lw=1, ls="--"))
label(106, 74, "VEHICLE (per car)", INK, 10)

box(5, 56, 16, 10, "2 x 18650\n(2S, 7.4 V nom.\n8.4 V full)")
box(25, 56, 13, 10, "2S BMS\n(balance)")
box(42, 56, 12, 10, "FUSE\nT2A 5x20")
box(58, 56, 12, 10, "ON/OFF\nswitch")
box(74, 56, 15, 10, "LM2596\n-> 5.0 V")
box(42, 40, 12, 9, "charge jack\n8.4 V CC/CV\n+ centre", fs=7.5)
box(58, 40, 14, 9, "divider\n10k / 4.7k\n-> GPIO36", fs=7.5)
box(70, 22, 20, 14, "ESP32 DevKit\n(GPIO25,26,27,\n14,32,33 out;\n34,35 in)", fs=7.8)
box(74, 40, 16, 11, "5 V loads:\nESP32-CAM, TF-Luna,\nHC-SR04 x2, DevKit VIN", fs=7.2)
box(46, 22, 18, 14, "3V3 loads:\nMPU6050 x2, OLED\n(+ pin 12 encoders)", fs=7.5)
box(94.5, 12, 8, 56, "GX20\n12-pin\nkeyed\n\n1 PWM L\n2 IN1\n3 IN2\n4 PWM R\n5 IN3\n6 IN4\n7 GND\n8 LOOP A\n9 LOOP B\n10 ENC L\n11 ENC R\n12 +3V3", fs=6.6)

for a, b in (((21, 61), (25, 61)), ((38, 61), (42, 61)), ((54, 61), (58, 61)), ((70, 61), (74, 61))):
    line([a, b], POWER, 2.2)
line([(56, 61), (56, 52), (48, 52), (48, 49)], POWER, 1.6)            # N1 -> charge jack
line([(72, 61), (72, 54), (65, 54), (65, 49)], POWER, 1.6)            # N2 -> divider
line([(81.5, 56), (81.5, 51)], POWER, 1.8)                            # 5 V
line([(84, 40), (84, 36)], POWER, 1.6)
line([(70, 29), (64, 29)], SIG, 1.4)
label(43.5, 54.2, "N1", POWER)
label(66.5, 55.5, "N2", POWER)
label(5, 52, "P- = pod GND (common)", MUTED)
for y in (58, 54.5, 51, 47.5, 44, 40.5):
    line([(90, 29), (92, 29), (92, y), (94.5, y)], SIG, 0.9)
line([(90, 27), (93, 27), (93, 37), (94.5, 37)], INK, 0.9)
line([(90, 25), (93.5, 25), (93.5, 20), (94.5, 20)], SIG, 0.9)
line([(64, 24), (68, 24), (68, 14), (94.5, 14)], SIG, 0.9)
# jumper loop
line([(97, 33.5), (92.8, 33.5), (92.8, 30.0), (97, 30.0)], SAFE, 2.0)
label(70, 18.5, "green: jumper 8-9 (enable loop)", SAFE, 7)

box(108, 50, 26, 14, "motor driver\n(small car: L298N\nbig car: own driver)\n10k pull-downs ENA/ENB", fs=7.5)
box(108, 28, 26, 13, "enable relay\ncoil via pins 8-9\nNO contact in the\nmotor supply", SAFE, fs=7.5)
box(108, 10, 26, 11, "LM393 encoders x2\n(VCC 3V3 from pin 12)", fs=7.5)
line([(102.5, 54), (108, 54)], SIG, 1.4)
line([(102.5, 32), (108, 32)], SAFE, 1.8)
line([(102.5, 16), (108, 16)], SIG, 1.4)
line([(121, 41), (121, 50)], POWER, 1.8)
label(122, 45.5, "motor supply\n(vehicle battery)", POWER, 7)

ax.text(2, 2.2, "PROVISIONAL 2026-11-26 - nothing delivered or wired. Pin names from hardware/firmware/esp32_devkit_hub/config.h "
        "(unchanged). Connector unplugged or cable cut = loop open = relay off = no motor supply. "
        "No physical E-stop on the pod: STOP is on the operator screen.", fontsize=7, color=MUTED)
fig.savefig(os.path.join(HERE, "wiring_diagram_v3.png"), bbox_inches="tight")
print("ok")
