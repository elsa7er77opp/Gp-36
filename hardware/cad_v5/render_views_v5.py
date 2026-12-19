"""render_views_v5.py - shaded software previews of the v5 interface (same approach as cad_v4/render_views.py)."""
import os, sys
sys.dont_write_bytecode = True
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import pod_interface_v5 as P

OUT = P.OUT
_, parts, env, _ = P.build_all()
COL = {"adapter_plate": "#9a9a9a", "tower": "#e08a2e", "car_guide_L": "#2f9e73", "car_guide_R": "#2f9e73"}
NOTE = "PRELIMINARY - all interface dimensions ASSUMED, cars not measured. Software preview. Not for manufacture."


def tris(wp, tol=0.25):
    v, f = wp.val().tessellate(tol, 0.3)
    if not f:
        return np.zeros((0, 3, 3))
    v = np.array([(p.x, p.y, p.z) for p in v])
    return v[np.array(f)]


def render(name, elev, azim, title, lim=((-105, 115), (-80, 80), (-30, 190)), only=None):
    fig = plt.figure(figsize=(9, 7), dpi=130)
    ax = fig.add_subplot(111, projection="3d")
    light = np.array([0.4, -0.5, 0.8]); light /= np.linalg.norm(light)
    all_t, all_c = [], []
    for nm, wp in list(parts.items()) + [("ENV_" + k, v) for k, v in env.items()]:
        if only and nm not in only:
            continue
        t = tris(wp)
        if not len(t):
            continue
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        shade = 0.45 + 0.55 * np.clip(np.abs(n @ light), 0, 1)
        base = np.array(P.V4.color_of(nm)) if nm.startswith("ENV_") else np.array(matplotlib.colors.to_rgb(COL.get(nm, "#3b78b5")))
        all_t.append(t); all_c.append(np.c_[np.clip(base[None, :] * shade[:, None], 0, 1), np.ones(len(t))])
    ax.add_collection3d(Poly3DCollection(np.concatenate(all_t), facecolors=np.concatenate(all_c), edgecolors="none"))
    ax.set_xlim(*lim[0]); ax.set_ylim(*lim[1]); ax.set_zlim(*lim[2])
    ax.set_box_aspect(tuple(b - a for a, b in lim))
    ax.view_init(elev=elev, azim=azim)
    ax.set_xlabel("X forward (mm)"); ax.set_ylabel("Y left (mm)"); ax.set_zlabel("Z up (mm)")
    ax.set_title(title, fontsize=10)
    fig.text(0.01, 0.01, NOTE, fontsize=7)
    fig.savefig(os.path.join(OUT, f"preview_v5_{name}.png"), bbox_inches="tight")
    plt.close(fig)


IFACE = ("adapter_plate", "car_guide_L", "car_guide_R")
render("iso_front", 22, -35, "GP36 pod v5: front-left view with car guides (green)")
render("iso_rear", 25, 140, "GP36 pod v5: rear-right view")
render("side", 0, -90, "GP36 pod v5: left side")
render("rear_section", 0, 180, "Interface from the rear: dovetail rails in guide grooves", ((-105, 115), (-62, 62), (-20, 20)), IFACE)
render("underside", -35, -50, "Underside: plate rails and guides", ((-105, 115), (-65, 65), (-20, 20)), IFACE)
render("guide_only", 40, -55, "Car guides only: groove, front stop, M3 lock, M6 slots", ((-55, 105), (-60, 60), (-20, 0)), ("car_guide_L", "car_guide_R"))
print("ok")
