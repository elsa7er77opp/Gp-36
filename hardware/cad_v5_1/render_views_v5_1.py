"""render_views_v5_1.py - shaded software previews of pod v5.1 and the tube guides (same method as cad_v5/render_views_v5.py)."""
import os
import sys

sys.dont_write_bytecode = True
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import pod_v5_1 as P

OUT = P.OUT
p, parts, env, _ = P.build_pod()
NOTE = "PRELIMINARY v5.1 - envelopes ASSUMED/web-sourced, nothing measured. Software preview. Not for manufacture."
COL = {"adapter_plate": "#9a9a9a", "tower": "#e08a2e", "battery_cradle": "#6d4fa3", "bms_tray": "#6d4fa3",
       "power_panel": "#c0392b", "battery_holder_2x18650": "#2b2b2b", "strap_15mm": "#444444", "bms_2s": "#1f7a3a",
       "connector_gx20_12": "#b0b0b0", "dc_jack_5521": "#202020", "fuse_holder_5x20": "#202020", "rocker_switch": "#202020",
       "guide": "#2f9e73", "tube": "#7f8c8d", "ubolt": "#c9a227", "sleeve": "#d35400"}


def tris(wp, tol=0.3):
    v, f = wp.val().tessellate(tol, 0.3)
    if not f:
        return np.zeros((0, 3, 3))
    v = np.array([(q.x, q.y, q.z) for q in v])
    return v[np.array(f)]


def color(nm):
    for k, c in COL.items():
        if nm == k or nm.startswith(k) or k in nm:
            return np.array(matplotlib.colors.to_rgb(c))
    if nm.startswith("ENV_"):
        return np.array(P.V4.color_of(nm[4:]))
    return np.array(matplotlib.colors.to_rgb("#3b78b5"))


def render(name, items, elev, azim, title, lim):
    fig = plt.figure(figsize=(9, 7), dpi=130)
    ax = fig.add_subplot(111, projection="3d")
    light = np.array([0.4, -0.5, 0.8]); light /= np.linalg.norm(light)
    all_t, all_c = [], []
    for nm, wp in items:
        t = tris(wp)
        if not len(t):
            continue
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        shade = 0.45 + 0.55 * np.clip(np.abs(n @ light), 0, 1)
        base = color(nm)
        all_t.append(t); all_c.append(np.c_[np.clip(base[None, :] * shade[:, None], 0, 1), np.ones(len(t))])
    ax.add_collection3d(Poly3DCollection(np.concatenate(all_t), facecolors=np.concatenate(all_c), edgecolors="none"))
    ax.set_xlim(*lim[0]); ax.set_ylim(*lim[1]); ax.set_zlim(*lim[2])
    ax.set_box_aspect(tuple(b - a for a, b in lim))
    ax.view_init(elev=elev, azim=azim)
    ax.set_xlabel("X forward (mm)"); ax.set_ylabel("Y left (mm)"); ax.set_zlabel("Z up (mm)")
    ax.set_title(title, fontsize=10)
    fig.text(0.01, 0.01, NOTE, fontsize=7)
    fig.savefig(os.path.join(OUT, f"preview_v5_1_{name}.png"), bbox_inches="tight")
    plt.close(fig)
    print(name, flush=True)


POD = list(parts.items()) + [("ENV_" + k, v) for k, v in env.items()]
FULL = ((-110, 115), (-75, 75), (-50, 190))
render("front", POD, 18, -30, "Pod v5.1, front-left: sensors unchanged, power pod at the rear", FULL)
render("rear", POD, 22, 150, "Pod v5.1, rear: switch, fuse, charge jack, GX20 connector on the rear panel", FULL)
render("top", POD, 89, -90, "Pod v5.1, top: battery under the raised perfboard, BMS tray, LM2596 moved", ((-110, 115), (-75, 75), (-50, 190)))
LOW = [(k, w) for k, w in POD if k in ("adapter_plate", "battery_cradle", "bms_tray", "power_panel") or
       any(s in k for s in ("battery_holder", "strap", "bms_2s", "connector_gx20", "dc_jack", "fuse_holder", "rocker", "lm2596", "standoff"))]
render("power_area", LOW, 35, 130, "Power area only (perfboard hidden): cradle, BMS tray, panel, LM2596", ((-105, 10), (-65, 65), (-5, 70)))
PLATE = [("adapter_plate", parts["adapter_plate"])]
for D in (20, 35):
    zc1 = P.b1_tube_center_z(D)
    items = PLATE + [("guide_B1_L", P.guide_b1(+1)), ("guide_B1_R", P.guide_b1(-1)),
                     ("tube_L", P.dummy_tube(+1, D, zc1)), ("tube_R", P.dummy_tube(-1, D, zc1)),
                     ("ubolt_L", P.ubolt_env(+1, D)), ("ubolt_R", P.ubolt_env(-1, D))]
    render(f"guide_B1_tube{D}", items, 12, 160, f"Guide B1 (V-saddle + M6 U-bolts) on dummy tubes D = {D} mm, rear view",
           ((-70, 110), (-70, 70), (-65, 15)))
    upL, capL, gL = P.b2_parts(+1)
    upR, capR, gR = P.b2_parts(-1)
    zc2 = P.G["z_c"] - P.V5.I["neck"]
    items = PLATE + [("guide_B2_upper_L", upL), ("guide_B2_cap_L", capL), ("guide_B2_upper_R", upR), ("guide_B2_cap_R", capR),
                     ("tube_L", P.dummy_tube(+1, D, zc2)), ("tube_R", P.dummy_tube(-1, D, zc2)),
                     ("sleeve_L", P.sleeve(D, at=(gL[0], P.V5.I["rail_y"], zc2))), ("sleeve_R", P.sleeve(D, at=(gR[0], -P.V5.I["rail_y"], zc2)))]
    render(f"guide_B2_tube{D}", items, 12, 160, f"Guide B2 (hinged clamp + sleeve) on dummy tubes D = {D} mm, rear view",
           ((-70, 110), (-70, 70), (-65, 15)))
print("ok")
