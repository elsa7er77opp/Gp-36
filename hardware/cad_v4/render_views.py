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


def tris(wp, tol=0.25):
    v, f = wp.val().tessellate(tol, 0.3)
    if not f:
        return np.zeros((0, 3, 3))
    v = np.array([(p.x, p.y, p.z) for p in v])
    return v[np.array(f)]


def render(name, elev, azim, title, lim=((-100, 115), (-80, 80), (-65, 190))):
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
            base = np.array(pod_cad.color_of(nm))
        else:
            base = np.array(matplotlib.colors.to_rgb(COL.get(nm, "#3b78b5")))
        cols = np.clip(base[None, :] * shade[:, None], 0, 1)
        alpha = 1.0
        all_t.append(t); all_c.append(np.c_[cols, np.full(len(cols), alpha)])
    ax.add_collection3d(Poly3DCollection(np.concatenate(all_t), facecolors=np.concatenate(all_c), edgecolors="none"))
    ax.set_xlim(*lim[0]); ax.set_ylim(*lim[1]); ax.set_zlim(*lim[2])
    ax.set_box_aspect(tuple(b - a for a, b in lim))
    ax.view_init(elev=elev, azim=azim)
    ax.set_xlabel("X forward (mm)"); ax.set_ylabel("Y left (mm)"); ax.set_zlabel("Z up (mm)")
    ax.set_title(title, fontsize=10)
    fig.text(0.01, 0.01, "PRELIMINARY - components from the 29 Oct component sheet (4 downloaded models, 6 modelled from datasheets); pod only (car not included). Not for manufacture.", fontsize=7)
    fig.savefig(os.path.join(OUT, f"preview_{name}.png"), bbox_inches="tight")
    plt.close(fig)


render("iso_front", 22, -35, "GP36 pod (preliminary): front-left view")
render("iso_rear", 25, 140, "GP36 pod (preliminary): rear-right view")
render("side", 0, -90, "GP36 pod (preliminary): left side (camera -15 deg, TF-Luna 0 deg)")
render("top", 89, -90, "GP36 pod (preliminary): top (HC-SR04 yaw +-15 deg)")
render("closeup_electronics", 35, -60, "Close-up: electronics bay (perfboard + DevKit, L298N, LM2596)", ((-100, 25), (-60, 60), (0, 50)))
render("closeup_sensors", 12, -25, "Close-up: sensor tower (ESP32-CAM, TF-Luna) and HC-SR04", ((20, 115), (-65, 65), (0, 185)))
print("ok")
