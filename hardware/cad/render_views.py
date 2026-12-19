"""render_views.py - shaded preview images of the preliminary pod (Z up). Run after pod_cad.py."""
import os
import numpy as np
import cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import pod_cad

OUT = pod_cad.OUT
parts, env = pod_cad.build()
COL = {"adapter_plate": "#9a9a9a", "tower": "#e08a2e"}


def tris(wp, tol=0.3):
    v, f = wp.val().tessellate(tol, 0.3)
    v = np.array([(p.x, p.y, p.z) for p in v])
    return v[np.array(f)]


def render(name, elev, azim, title):
    fig = plt.figure(figsize=(9, 7), dpi=130)
    ax = fig.add_subplot(111, projection="3d")
    light = np.array([0.4, -0.5, 0.8]); light /= np.linalg.norm(light)
    all_t, all_c = [], []
    for nm, wp in list(parts.items()) + [("ENV_" + k, v) for k, v in env.items()]:
        t = tris(wp)
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        shade = 0.45 + 0.55 * np.clip(n @ light, 0, 1)
        if nm.startswith("ENV_"):
            green = any(k in nm for k in ("devkit_v1", "perfboard", "l298n", "lm2596", "mpu", "lm393", "hc_sr04", "oled"))
            c = "#2f6b3a" if green else "#3a3a44"
            if "tf_luna" in nm: c = "#20242a"
            if "battery" in nm: c = "#6b5a2f"
            if "standoff" in nm or "terminal" in nm or "headers" in nm: c = "#d9d4c7" if "standoff" in nm else "#2d6fb3"
        else:
            c = COL.get(nm, "#3b78b5")
        base = np.array(matplotlib.colors.to_rgb(c))
        cols = np.clip(base[None, :] * shade[:, None], 0, 1)
        alpha = 1.0
        all_t.append(t); all_c.append(np.c_[cols, np.full(len(cols), alpha)])
    ax.add_collection3d(Poly3DCollection(np.concatenate(all_t), facecolors=np.concatenate(all_c), edgecolors="none"))
    ax.set_xlim(-100, 115); ax.set_ylim(-80, 80); ax.set_zlim(-65, 190)
    ax.set_box_aspect((215, 160, 255))
    ax.view_init(elev=elev, azim=azim)
    ax.set_xlabel("X forward (mm)"); ax.set_ylabel("Y left (mm)"); ax.set_zlabel("Z up (mm)")
    ax.set_title(title, fontsize=10)
    fig.text(0.01, 0.01, "PRELIMINARY - components from the 29 Oct component sheet, outer sizes from datasheets; car not measured. Not for manufacture.", fontsize=7)
    fig.savefig(os.path.join(OUT, f"preview_{name}.png"), bbox_inches="tight")
    plt.close(fig)


render("iso_front", 22, -35, "GP36 pod (preliminary): front-left view")
render("iso_rear", 25, 140, "GP36 pod (preliminary): rear-right view")
render("side", 0, -90, "GP36 pod (preliminary): left side (camera -15 deg, TF-Luna 0 deg)")
render("top", 89, -90, "GP36 pod (preliminary): top (HC-SR04 yaw +-15 deg)")
print("ok")
