"""render_views_v5_3.py - labelled software previews of pod v5.3 (D6): labelled pod views, power area with the battery
tray pulled out, exploded mounting views (flat deck + Type A guides; steel tubes + bridge + saddles, 0 and 90 deg),
side/rear view with main dimensions, aluminium flat-bar hole pattern drawing. Same shading method as v5/v5.1.
Run from this folder with the CadQuery venv. Output: out/*.png
"""
import os
import sys

sys.dont_write_bytecode = True
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import proj3d
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pod_v5_3 as P3
P = P3.P2                                   # unchanged v5.3 vehicle side and drawing helpers
P.build_pod, P.OUT = P3.build_pod, P3.OUT   # pod = v5.3

OUT = P.OUT
NOTE = "PRELIMINARY v5.3 - software model, envelopes ASSUMED/web-sourced, nothing measured or printed. Not for manufacture."
COL = {"tower_cap": "#16a085", "cam_hood": "#222222", "elec_cover": "#dfe6c8", "us_base": "#3b78b5", "us_carrier": "#85c1e9",
       "nut_M3_cap": "#c9a227", "adapter_plate": "#9a9a9a", "tower": "#e08a2e", "power_panel": "#c0392b", "battery_door": "#e74c3c",
       "battery_tray": "#6d4fa3", "pb_frame": "#8e6fc1", "battery_holder": "#2b2b2b", "bms_2s": "#1f7a3a",
       "connector_gx20": "#b0b0b0", "dc_jack": "#202020", "fuse_holder": "#202020", "rocker_switch": "#202020",
       "guide_A": "#2f9e73", "bridge": "#3c8dbc", "saddle": "#f1c40f", "pad_": "#111111", "tube": "#7f8c8d",
       "ubolt": "#c9a227", "nut_M6": "#c9a227", "bolt_M6": "#c9a227", "deck_dummy": "#a0835a", "alu_bar": "#d0d6dc",
       "clamp_bar": "#7a7a7a", "screws_nuts": "#c9a227", "screw_M3": "#c9a227", "nut_M3": "#c9a227"}

p, parts, env = P.build_pod()
POD = dict(parts)
POD.update({"ENV_" + k: w for k, w in env.items()})
_TRI = {}


def tris(nm, wp, tol=0.3):
    key = (nm, id(wp))
    if key not in _TRI:
        v, f = wp.val().tessellate(tol, 0.3)
        _TRI[key] = np.zeros((0, 3, 3)) if not f else np.array([(q.x, q.y, q.z) for q in v])[np.array(f)]
    return _TRI[key]


def color(nm):
    n = nm[4:] if nm.startswith("ENV_") else nm
    for k, c in COL.items():
        if n.startswith(k) or k in n:
            return np.array(matplotlib.colors.to_rgb(c))
    if nm.startswith("ENV_"):
        return np.array(P.V4.color_of(n))
    return np.array(matplotlib.colors.to_rgb("#3b78b5"))


def centre(items, names, off=(0, 0, 0)):
    pts = np.concatenate([tris(n, items[n]).reshape(-1, 3) for n in names if n in items])
    return tuple((pts.min(0) + pts.max(0)) / 2 + np.array(off))


def render(fname, items, elev, azim, title, lim, labels=(), offsets=None, ortho=False, dims=(), size=(10, 7.5), extra=None):
    """items: dict name -> workplane; offsets: dict name -> (dx,dy,dz) exploded shift; labels: (text, xyz, (dx_pt, dy_pt))."""
    offsets = offsets or {}
    fig = plt.figure(figsize=size, dpi=130)
    ax = fig.add_subplot(111, projection="3d")
    if ortho:
        ax.set_proj_type("ortho")
    light = np.array([0.4, -0.5, 0.8]); light /= np.linalg.norm(light)
    all_t, all_c = [], []
    for nm, wp in items.items():
        t = tris(nm, wp)
        if not len(t):
            continue
        t = t + np.array(offsets.get(nm, (0, 0, 0)))
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        shade = 0.45 + 0.55 * np.clip(np.abs(n @ light), 0, 1)
        all_t.append(t); all_c.append(np.c_[np.clip(color(nm)[None, :] * shade[:, None], 0, 1), np.ones(len(t))])
    ax.add_collection3d(Poly3DCollection(np.concatenate(all_t), facecolors=np.concatenate(all_c), edgecolors="none"))
    ax.set_xlim(*lim[0]); ax.set_ylim(*lim[1]); ax.set_zlim(*lim[2])
    ax.set_box_aspect(tuple(b - a for a, b in lim))
    ax.view_init(elev=elev, azim=azim)
    ax.set_xlabel("X forward (mm)", fontsize=7); ax.set_ylabel("Y left (mm)", fontsize=7); ax.set_zlabel("Z up (mm)", fontsize=7)
    ax.tick_params(labelsize=6)
    ax.set_title(title, fontsize=10)
    for (a, b, txt) in dims:                                     # dimension lines in 3D
        a, b = np.array(a), np.array(b)
        ax.plot(*zip(a, b), color="k", lw=0.9)
        ax.scatter(*zip(a, b), color="k", s=6)
        m = (a + b) / 2
        if txt:
            ax.text(*m, txt, fontsize=8, color="k", ha="center", va="center", bbox=dict(fc="white", ec="none", alpha=0.85, pad=1))
    fig.canvas.draw()
    for txt, xyz, (dx, dy) in labels:
        x2, y2, _ = proj3d.proj_transform(*xyz, ax.get_proj())
        ax.annotate(txt, xy=(x2, y2), xytext=(dx, dy), textcoords="offset points", fontsize=7.5,
                    bbox=dict(boxstyle="round,pad=0.25", fc="#fffbe6", ec="#555555", lw=0.6),
                    arrowprops=dict(arrowstyle="->", color="#222222", lw=0.8))
    if extra:
        extra(fig, ax)
    fig.text(0.01, 0.01, NOTE, fontsize=6.5)
    fig.savefig(os.path.join(OUT, fname), bbox_inches="tight")
    plt.close(fig)
    print(fname, flush=True)


def env_names(prefix):
    return ["ENV_" + k for k in env if k.startswith(prefix)]


# ---------------------------------------------------------------- 1-2 labelled pod views
FULL = ((-115, 135), (-85, 85), (-20, 205))
L = [("ESP32-CAM + lens hood (F2)", centre(POD, ["cam_hood"]), (45, 30)),
     ("Tower cap (F2)", centre(POD, ["tower_cap"]), (-90, 20)),
     ("TF-Luna lidar", centre(POD, env_names("tf_luna")), (60, 0)),
     ("Tower 175 mm", centre(POD, ["tower"], (0, 0, 30)), (-100, 25)),
     ("HC-SR04 L: pitch 0..+15 (+9)\nyaw 0..30 (F1)", centre(POD, ["us_carrier_L"]), (25, 60)),
     ("HC-SR04 R", centre(POD, ["us_carrier_R"]), (55, -55)),
     ("Electronics cover (F3, optional)", centre(POD, ["elec_cover"], (0, -25, 10)), (-140, 30)),
     ("Cable tie lugs on plate (F4)", (0, -53, 9), (-90, -60)),
     ("Adapter plate 200 x 120", (70, -55, 2), (60, -75)),
     ("Rear power panel", centre(POD, ["power_panel"], (0, 30, 20)), (-50, 55))]
render("labelled_v5_3_front.png", POD, 18, -30, "Pod v5.3 front-left (labelled)", FULL, L, size=(11, 8.5))

L = [("GX20 12-pin connector", (-104, -36, 48), (-150, -5)),
     ("Rocker switch", (-104, 36, 48), (95, -10)),
     ("Charge jack 8.4 V", (-103, 0, 76), (70, 75)),
     ("Fuse T2A", (-110, -36, 77), (-130, 30)),
     ("Battery door (1 x M3)", (-103, 10, 18), (40, -60)),
     ("Cable tie lugs on tower (F4)", (49, 17, 122), (90, 25)),
     ("Tower cap (F2)", (55, 0, 188), (60, 25))]
render("labelled_v5_3_rear.png", POD, 22, 160, "Pod v5.3 rear (labelled)", FULL, L, size=(11, 8.5))

# close-up of the HC-SR04 pitch bracket
hc = {}
for k, w in POD.items():
    if k in ("us_base_L", "us_carrier_L") or k.startswith(("ENV_hc_sr04_L", "ENV_screw_M3x8_uspitch_L")):
        hc[k] = w
L = [("Pitch carrier 0..+15 deg (3 deg steps)", centre(hc, ["us_carrier_L"], (0, 0, 12)), (-150, 40)),
     ("Lock screw in arc slot", centre(hc, ["ENV_screw_M3x8_uspitch_L_lock_a"]), (90, -45)),
     ("Pivot screw M3", centre(hc, ["ENV_screw_M3x8_uspitch_L_pivot_a"]), (-110, -50)),
     ("Yaw base (same plate pivot + arc)", (80, 66, 6), (-60, -70))]
render("labelled_v5_3_hcsr04_bracket.png", hc, 14, 65, "F1: HC-SR04 bracket (left), default pitch +9 deg, yaw 15 deg",
       ((65, 130), (15, 85), (0, 55)), L)

# ---------------------------------------------------------------- 3 power area, tray pulled out, door removed
low = {k: w for k, w in POD.items() if k in ("adapter_plate", "power_panel", "battery_door", "battery_tray", "pb_frame")
       or any(s in k for s in ("battery_holder", "bms_2s", "connector_gx20", "dc_jack", "fuse_holder", "rocker", "lm2596"))}
off = {"battery_tray": (-75, 0, 0), "ENV_battery_holder_2x18650": (-75, 0, 0), "battery_door": (-30, 0, 45)}
L = [("Battery tray (slides out, vents)", centre(low, ["battery_tray"], (-75, 0, -5)), (60, -50)),
     ("2 x 18650 holder (2 x M3 to tray)", centre(low, ["ENV_battery_holder_2x18650"], (-75, 0, 10)), (60, 60)),
     ("Door removed (1 x M3 + printed pin)", centre(low, ["battery_door"], (-30, 0, 45)), (40, 80)),
     ("Tray guides = panel feet + lips", (-75, 48, 10), (-170, -70)),
     ("Perfboard frame: 4 posts + floor (D4)", centre(low, ["pb_frame"], (0, 0, 8)), (-90, 95)),
     ("BMS 2S in frame tray", centre(low, ["ENV_bms_2s"]), (150, 30)),
     ("LM2596 on frame bosses", centre(low, ["ENV_" + k for k in env if k.startswith("lm2596")]), (-170, 30)),
     ("Opening 87 x 26 in panel", (-100, -20, 18), (-60, -95)),
     ("Strain-relief shelf under GX20 (F4)", (-66, -36, 33), (110, -5))]
render("labelled_v5_3_battery_tray_out.png", low, 30, 140,
       "D3: battery tray pulled out through the rear door (perfboard hidden, not touched)", ((-185, 30), (-70, 70), (-5, 95)), L, off)

# ---------------------------------------------------------------- 4 exploded mounting (a): flat deck + Type A guides
vp, ve = P.deck_case()
items = dict(POD); items.update(vp); items.update({"ENV_" + k: w for k, w in ve.items()})
off = {k: (-140, 0, 70) for k in POD}
off.update({k: (0, 0, 30) for k in vp})
off.update({"ENV_" + k: (0, 0, 30) for k in ve if k.startswith("bolt")})
L = [("Pod (slides in from the rear,\nthen 1 x M3 lock per guide)", (-140 + 10, 0, 70 + 120), (-30, 40)),
     ("Type A guide L / R (PETG, D2 walls >= 3 mm)", (25, 59, 30 - 10), (40, 40)),
     ("M6 low-head bolts (head <= 4 mm)", (86, -49, 30 - 6), (40, -30)),
     ("Flat vehicle deck (dummy)", (120, -80, -20), (20, -40)),
     ("Rails into grooves", (-140 - 40, 30, 70 - 8), (-60, -40))]
render("exploded_v5_3_a_flat_deck.png", items, 22, -55, "Exploded mounting (a): flat deck with Type A guides", ((-260, 160), (-110, 110), (-30, 270)), L, off,
       size=(11, 8))

# ---------------------------------------------------------------- 5-6 exploded mounting (b): steel tubes + bridge + saddles
smin, smax = P.spacing_range()
mid = round((smin + smax) / 2, 1)
for orient, D in ((0, 35), (90, 25)):
    vp, ve = P.bridge_case(orient, D, mid)
    items = dict(POD); items.update(vp); items.update({"ENV_" + k: w for k, w in ve.items()})
    off = {k: (-170, 0, 130) for k in POD}
    off.update({k: (0, 0, 70) for k in vp if k.startswith("guide_A")})
    off.update({"ENV_" + k: (0, 0, 70) for k in ve if k.startswith(("bolt_M6", "nut_M6"))})
    off.update({k: (0, 0, 30) for k in vp if k == "bridge"})
    off.update({"ENV_" + k: (0, 0, -0) for k in ve if k.startswith(("ubolt", "pad", "tube"))})
    tag = "tubes along X (0 deg)" if orient == 0 else "tubes across X (90 deg, bridge turned)"
    sad = [k for k in vp if k.startswith("saddle_")][0]
    tub = [k for k in ve if k.startswith("tube_")]
    L = [("Pod v5.3", centre(POD, ["tower"], (-170, 0, 130 + 40)), (-60, 30)),
         ("Type A guides on top (M6 into captive nuts)", (25, 59, 70 - 10), (50, 50)),
         (f"Bridge plate 214 x 210 (PETG)\nslots: spacing {smin:.0f}-{smax:.0f} mm", centre(vp, ["bridge"], (0, 0, 30)), (80, 20)),
         ("V-saddle + 1.5 mm rubber pad", centre(vp, [sad]), (130, -15)),
         ("Square M6 U-bolt, nuts on the band", centre({"u": ve[[k for k in ve if k.startswith('ubolt_')][0]]}, ["u"]), (-140, -60)),
         (f"Steel tubes D{D}, spacing {mid} mm", centre({"t": ve[tub[0]]}, ["t"]), (30, -55))]
    render(f"exploded_v5_3_b_tubes_{orient}deg.png", items, 22, -55, f"Exploded mounting (b): steel tubes, {tag}",
           ((-300, 180), (-130, 130), (-75, 330)), L, off, size=(11, 8.5))

# ---------------------------------------------------------------- 7 side + rear view with main dimensions (type A on deck)
vp, ve = P.deck_case()
items = dict(POD); items.update(vp)
zmax = max(w.val().BoundingBox().zmax for w in POD.values())
zdeck = P.GUIDE_BOT
dims = [((-100, -90, -32), (100, -90, -32), "plate 200"),
        ((70, -90, P.T), (70, -90, P.T + p["tower_h"]), "tower 175\n(above plate top)"),
        ((200, -90, zdeck), (200, -90, zmax), f"overall {zmax - zdeck:.0f}\n(deck to top)"),
        ((135, -90, zdeck), (135, -90, p["cam_h"]), f"camera pivot\n{p['cam_h'] - zdeck:.0f} above deck"),
        ((82.5, -90, p["cam_h"]), (135, -90, p["cam_h"]), "")]
render("side_dims_v5_3.png", items, 0, -90, "Side view (from the right), Type A guides on a flat deck - main dimensions (mm)",
       ((-130, 230), (-100, 100), (-40, 210)), dims=dims, ortho=True, size=(11, 8))
dims = [((-110, -30, -24), (-110, 30, -24), "rail spacing 60"),
        ((-110, -60, 200), (-110, 60, 200), "plate width 120"),
        ((-110, -59, -30), (-110, 59, -30), "guide pair 118"),
        ((-110, 85, P.T), (-110, 85, P.P52["panel"]["z1"]), "panel 88")]
render("rear_dims_v5_3.png", items, 0, 180, "Rear view - rail spacing, plate width, guides (mm)",
       ((-130, 130), (-100, 100), (-40, 210)), dims=dims, ortho=True, size=(9, 8))

# ---------------------------------------------------------------- 8 bridge case previews (min / max spacing)
for orient, D, s in ((0, 35, smin), (0, 20, smax), (90, 35, smax)):
    vp, ve = P.bridge_case(orient, D, s)
    items = {"adapter_plate": parts["adapter_plate"]}
    items.update(vp); items.update({"ENV_" + k: w for k, w in ve.items()})
    L = [(f"tubes D{D}, spacing {s} mm", centre({"t": ve["tube_0"]}, ["t"]), (40, -40))]
    render(f"preview_v5_3_bridge_{orient}deg_D{D}_s{s:.0f}.png", items, 25, -60, f"Bridge on dummy tubes, {orient} deg, D{D}, spacing {s} mm",
           ((-160, 210), (-150, 150), (-80, 20)), L)


# ---------------------------------------------------------------- 9 aluminium flat-bar hole pattern drawing
def bar_drawing():
    fig, axs = plt.subplots(2, 1, figsize=(12, 7.5), dpi=130)
    for ax, orient in zip(axs, (0, 90)):
        s = 200.0
        b = P.bar_layout(orient, s)[0]
        Lb = b["L"]
        ax.add_patch(plt.Rectangle((0, -15), Lb, 30, fc="#e6e9ec", ec="k", lw=1))
        a0 = b["from"]
        rows = []
        for kind, x, y in b["holes"]:
            u = (y if b["axis"] == "Y" else x) - a0
            v = (x if b["axis"] == "Y" else y) - b["c"]
            if b["axis"] == "Y":
                v = -v
            ax.add_patch(plt.Circle((u, v), 3.3 if "countersunk" in kind else 2.5, fc="white", ec="k"))
            if "countersunk" in kind:
                ax.add_patch(plt.Circle((u, v), 6.4, fill=False, ec="k", ls="--", lw=0.6))
            rows.append((u, v, kind))
        rows.sort()
        for i, (u, v, kind) in enumerate(rows):
            ax.annotate(f"{u:.1f}", (u, 15), (u, 24 + (i % 2) * 7), ha="center", fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.4))
        ax.set_xlim(-10, Lb + 10); ax.set_ylim(-28, 42); ax.set_aspect("equal")
        ax.set_yticks([]); ax.set_xlabel("mm from bar end")
        if orient == 0:
            ttl = (f"0 deg (tubes along X): 2 bars along Y at x = -35 / 85, example s = {s:.0f} mm -> L = {Lb:.0f} mm. "
                   f"Guide holes M6 tapped (tap drill 5.0) at 'y = +-49' (offset {P.BAR['guide_bolt_shift']} mm in the guide slot); "
                   f"saddle holes 6.6 + 90 deg countersink at y = +-s/2 +-24, line offset +{P.BAR['leg_shift']} mm.")
        else:
            ttl = (f"90 deg (tubes across X): 2 bars along X at y = +-55, example s = {s:.0f} mm -> L = {Lb:.0f} mm. "
                   f"Guide holes M6 tapped at x = -35 / 85 (y = +-49); saddle holes at x = 25 -+ s/2 +-24 (y = +-61).")
        ax.set_title("\n".join([ttl[i:i + 150] for i in range(0, len(ttl), 150)]), fontsize=8)
    fig.text(0.01, 0.01, "PRELIMINARY - aluminium 6061 flat bar 30 x 5 (ASSUMED stock), length per car: L = max(s + 66, 116) mm "
             "(0 deg) / from the outer saddle or guide hole + 9 mm each end (90 deg). Edge distance 9 mm. Solid circles = holes; dashed = "
             "countersink dia 12.8. Hole positions from pod_v5_2.bar_layout(); re-run with the measured spacing.", fontsize=7)
    fig.savefig(os.path.join(OUT, "bar_drawing_v5_3.png"), bbox_inches="tight")
    plt.close(fig)
    print("bar_drawing_v5_3.png", flush=True)


bar_drawing()
print("ok")
