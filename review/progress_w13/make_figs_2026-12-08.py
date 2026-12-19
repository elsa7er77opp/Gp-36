"""Figures for the 2026-12-08 task answers (Claude chat). Data from cad_v5_3/out/v5_3_report.json, Progress_Review_W8 (seed table),
CONTROL_MODEL_REPORT.md (plant numbers). Controller comparison uses a SIMPLIFIED first-order speed model (calculated)."""
import json, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
OUT = "MEETING_2026-12-08/figs/"
r = json.load(open("hardware/cad_v5_3/out/v5_3_report.json"))
pp = r["pod_parts"]; opt = set(r["optional_parts"])
names = {"adapter_plate": "Adapter plate", "tower": "Tower", "power_panel": "Power panel", "pb_frame": "Perfboard frame",
         "battery_tray": "Battery tray", "tower_cap": "Tower cap", "luna_bracket": "TF-Luna bracket", "cam_bracket": "Camera bracket",
         "battery_door": "Battery door"}
std = {k: v["mass_100pct_g"] for k, v in pp.items() if k not in opt}
groups = {}
for k, m in std.items():
    if k.startswith("us_"): groups["HC-SR04 brackets (x2)"] = groups.get("HC-SR04 brackets (x2)", 0) + m
    elif k.startswith("imu_"): groups["IMU plates (x2)"] = groups.get("IMU plates (x2)", 0) + m
    else: groups[names.get(k, k)] = m
printed = sum(std.values()); total = r["mass_and_com"]["pod_standard_g"]; other = total - printed
items = sorted(groups.items(), key=lambda x: x[1]) + [("Bought items (sensors, ESP32s, battery, BMS, wiring est.)", other)]
fig, ax = plt.subplots(figsize=(8, 4.6))
cols = ["#7aa6d6"] * (len(items) - 1) + ["#e8892b"]
ax.barh([i[0] for i in items], [i[1] for i in items], color=cols)
for y, (n, m) in enumerate(items): ax.text(m + 3, y, f"{m:.1f} g", va="center", fontsize=8)
ax.set_xlabel("mass (g)"); ax.set_xlim(0, max(i[1] for i in items) * 1.18)
ax.set_title(f"Pod v5.3 mass {total:.1f} g (estimate, limit 1000 g)\nprinted parts {printed:.1f} g (blue, 100 % PLA) + bought items {other:.1f} g (orange)", fontsize=9)
fig.tight_layout(); fig.savefig(OUT + "t1_mass_breakdown.png", dpi=170); plt.close(fig)
print("printed", printed, "other", other)
# adapter comparison
va = r["mass_and_com"]["vehicle_adapter_unchanged_from_v5_2"]; print(va)
fig, ax = plt.subplots(figsize=(8, 2.8))
deck = [k for k in va if "deck" in k][0]
rows = [("Small car: flat deck\n(2 guide blocks)", [(va[deck], "#7aa6d6", "printed guides")]),
        ("Steel car: tubes, 40 % infill\n(bridge + guides + saddles)", [(va["vehicle_adapter_bridge_printed_est_40pct_infill_g"], "#7aa6d6", "printed"), (va["vehicle_adapter_bridge_hardware_steel_est_g"], "#8a8f99", "steel U-bolts/nuts"), (va["vehicle_adapter_bridge_rubber_pads_est_g"], "#3c3c3c", "pads")]),
        ("Steel car: tubes, 100 % infill", [(va["vehicle_adapter_bridge_printed_100pct_PETG_g"], "#7aa6d6", "printed"), (va["vehicle_adapter_bridge_hardware_steel_est_g"], "#8a8f99", "steel"), (va["vehicle_adapter_bridge_rubber_pads_est_g"], "#3c3c3c", "pads")])]
for y, (lab, segs) in enumerate(rows):
    x = 0
    for m, c, _ in segs: ax.barh(y, m, left=x, color=c); x += m
    ax.text(x + 8, y, f"{x:.0f} g  (+ pod 672.6 g = {x + 672.6:.0f} g)", va="center", fontsize=8)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r_[0] for r_ in rows], fontsize=8); ax.invert_yaxis()
ax.set_xlim(0, 1250); ax.set_xlabel("vehicle adapter mass (g), estimate"); ax.set_title("Vehicle adapter mass per car (estimate, not weighed)", fontsize=9)
fig.tight_layout(); fig.savefig(OUT + "t1_adapter_mass.png", dpi=170); plt.close(fig)
# seeds
mods = ["YOLOv8n", "YOLO11n", "YOLOv8s"]; s0 = [0.649, 0.683, 0.691]; s1 = [0.676, 0.655, 0.673]
fig, ax = plt.subplots(figsize=(7, 3.2)); x = np.arange(3)
ax.bar(x - 0.18, s0, 0.36, label="seed 0", color="#7aa6d6"); ax.bar(x + 0.18, s1, 0.36, label="seed 1", color="#e8892b")
for i in range(3):
    ax.text(i - 0.18, s0[i] + 0.003, f"{s0[i]:.3f}", ha="center", fontsize=8); ax.text(i + 0.18, s1[i] + 0.003, f"{s1[i]:.3f}", ha="center", fontsize=8)
ax.set_xticks(x); ax.set_xticklabels(mods); ax.set_ylim(0.6, 0.72); ax.set_ylabel("mAP50 (CARD validation, 2,135 img)")
ax.legend(fontsize=8); ax.set_title("Same model, same data, same settings - only the seed changes (W8, 640 px, 15 epochs)", fontsize=9)
fig.tight_layout(); fig.savefig(OUT + "t2_seeds.png", dpi=170); plt.close(fig)
# subsystems block diagram
fig, ax = plt.subplots(figsize=(10, 6.2)); ax.set_xlim(0, 100); ax.set_ylim(0, 64); ax.axis("off")
def box(x, y, w, h, t, c):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4", fc=c, ec="#333", lw=0.8)); ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=7.6)
def arr(x1, y1, x2, y2, t=""):
    ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="->", lw=0.9, color="#333"))
    if t: ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.8, t, fontsize=6.5, ha="center", color="#333")
S, P, C, A, W, H, M = "#dcebf7", "#fde4c8", "#e3f1dc", "#f3d9d9", "#fff6c2", "#ece3f5", "#eeeeee"
box(2, 50, 20, 9, "1 Sensing\nESP32-CAM (OV2640)\nTF-Luna LiDAR (from university)", S)
box(2, 37, 20, 9, "1 Sensing\n2 x HC-SR04 ultrasonic\n2 x MPU6050 IMU", S)
box(30, 38, 22, 13, "2 Processing on the pod\nESP32 DevKit hub\n(sensor reading, FSM,\nspeed PI, watchdog)", P)
box(62, 50, 22, 9, "3 Laptop (off-board)\nYOLO11 hazard detection,\noperator screen + STOP", P)
box(62, 34, 22, 10, "4 Communication\nWi-Fi (camera stream,\ncommands, telemetry)", W)
box(30, 22, 22, 11, "5 Actuation (on the vehicle)\nL298N driver + 4 DC motors\n+ wheel encoders", A)
box(62, 18, 22, 11, "6 Safety\nscreen STOP, link-loss stop\n(300 ms), enable loop", H)
box(2, 18, 20, 11, "7 Power\n2S 18650 + BMS, fuse,\nswitch, LM2596 5 V", C)
box(2, 2, 82, 9, "8 Mechanical: pod (tower, adapter plate, brackets, battery tray, power panel) on dovetail rails + guide blocks / tube bridge on the vehicle", M)
arr(22, 53, 30, 48, "UART / I2C / GPIO"); arr(22, 41, 30, 43)
arr(22, 56, 62, 56, "MJPEG stream (CAM via Wi-Fi)")
arr(52, 46, 62, 40, ""); arr(62, 37, 52, 42, "")
arr(73, 50, 73, 44, ""); arr(41, 38, 41, 33, "PWM / DIR via GX20")
arr(12, 29, 12, 37, "5 V / 7.4 V"); arr(62, 23, 52, 25, "enable loop"); arr(73, 34, 73, 29, "")
ax.text(50, 62.5, "GP36 subsystems and interfaces", ha="center", fontsize=11, weight="bold")
fig.tight_layout(); fig.savefig(OUT + "t4_subsystems.png", dpi=170); plt.close(fig)
# controllers on a simplified first-order speed model
K = 0.552 / 0.784; tau = 0.042; Ts = 0.02; T = 2.0; vref = 0.30; umax = 0.784
def sim(kind):
    n = int(T / 0.001); v = 0.0; u = 0.0; I = 0.0; e_prev = 0.0; vs = []; us = []; vm_prev = 0.0
    rng = np.random.default_rng(1)
    for i in range(n):
        t = i * 0.001
        if i % int(Ts / 0.001) == 0:
            vm = v + rng.normal(0, 0.004)          # speed estimate noise (edge-period estimate, ASSUMED 4 mm/s rms)
            e = vref - vm
            if kind == "on/off": u = umax if e > 0.01 else (0.0 if e < -0.01 else u)
            elif kind == "P": u = 2.0 * e
            elif kind == "PI":
                I_new = I + 6.976 * e * Ts; u_try = 0.0698 * e + I_new
                if 0 <= u_try <= umax: I = I_new
                u = 0.0698 * e + I
            elif kind == "PID":
                I_new = I + 6.976 * e * Ts; d = -(vm - vm_prev) / Ts; u_try = 0.0698 * e + I_new + 0.02 * d
                if 0 <= u_try <= umax: I = I_new
                u = 0.0698 * e + I + 0.02 * d
            u = min(max(u, 0.0), umax); vm_prev = vm
        dist = 0.0   # no disturbance in this simplified comparison (disturbances: see the full MATLAB model)
        v += 0.001 * ((K * u - v) / tau + dist)
        vs.append(v); us.append(u)
    return np.array(vs), np.array(us)
tt = np.arange(int(T / 0.001)) * 0.001
fig, ax = plt.subplots(2, 1, figsize=(8, 5.2), sharex=True)
for kind, c in (("on/off", "#999999"), ("P", "#e8892b"), ("PI", "#1d4ed8"), ("PID", "#2a9d4b")):
    v, u = sim(kind); ax[0].plot(tt, v, color=c, lw=1.2, label=kind); ax[1].plot(tt, u, color=c, lw=0.9)
ax[0].axhline(vref, color="k", ls=":", lw=0.8); 
ax[0].set_ylabel("speed (m/s)"); ax[0].legend(fontsize=8, ncol=4); ax[1].set_ylabel("PWM duty"); ax[1].set_xlabel("time (s)")
ax[0].set_title("Controllers on a SIMPLIFIED first-order speed model (calculated; K 0.70 m/s per duty, tau 0.042 s, Ts 20 ms)", fontsize=9)
fig.tight_layout(); fig.savefig(OUT + "t5_controllers.png", dpi=170); plt.close(fig)
for kind in ("on/off", "P", "PI", "PID"):
    v, u = sim(kind); seg = v[1500:2000]; seg2 = u[1500:2000]
    print(kind, "mean 1.5-2 s", round(seg.mean(), 4), "ripple", round(seg.std(), 4), "duty std", round(seg2.std(), 4))
