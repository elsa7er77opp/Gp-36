"""Stage 62 - CadQuery-free review of hardware/cad_v5/pod_interface_v5.py and tower section check.

Status: CALCULATED from assumed CAD parameters. NOT a CAD kernel result, NOT FEA, nothing measured.
Reads parameters from the v4/v5 sources with ast (imports neither, writes nothing there).
Tower section is rasterised from the cut list in hardware/cad_v4/pod_cad.py::tower().
Run: venv\\Scripts\\python.exe -B review\\stage62\\v5_static_review.py
"""
import ast, json, math, os
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "review", "stage62", "v5_static_review.json")


def literal_dict(path, name):
    tree = ast.parse(open(path, encoding="utf-8").read())
    for n in tree.body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == name:
            return ast.literal_eval(n.value)
    raise KeyError(name)


I = literal_dict(os.path.join(ROOT, "hardware", "cad_v5", "pod_interface_v5.py"), "I")
P = literal_dict(os.path.join(ROOT, "hardware", "cad_v4", "pod_cad.py"), "PARAMS")

# Inputs from review/plan_W10/POD_MASS_AND_TOWER_HANDCALC_2026-11-23.md section 2
E_MPA, STRENGTH_MPA = 2150.0, 32.4
M_CAM, Z_CAM, M_LUNA, Z_LUNA, M_TOWER, L = 0.0222, 160.0, 0.0203, 112.0, 0.1188, 175.0
G_SWEEP = (1, 2, 3, 5)
G0 = 9.81


def interface_checks():
    r, h, g = I["root_w"], I["height"], I["clear"]
    t = math.tan(math.radians(I["flank_deg"]))
    tip = r + 2 * h * t
    groove_half = lambda z: (r / 2 + g) + ((tip / 2 + g) - (r / 2 + g)) * z / (h + g)  # as coded in profile(grow)
    rail_half = lambda z: r / 2 + (tip - r) / 2 * z / h
    gap_root, gap_tip = groove_half(0) - rail_half(0), groove_half(h) - rail_half(h)
    cosf = math.cos(math.radians(I["flank_deg"]))
    yc, W = I["rail_y"], I["guide_w"]
    outer = yc + W / 2
    ys = yc + 17.4  # pod_interface_v5.py guide()
    slot = (ys - I["slot_l"] / 2, ys + I["slot_l"] / 2)
    pocket = (ys - (I["slot_l"] + 6) / 2, ys + (I["slot_l"] + 6) / 2)
    groove_edge_top = yc + groove_half(0)
    groove_edge_pocket_floor = yc + groove_half(I["pocket_d"])
    groove_edge_bottom = yc + groove_half(h + g)
    x1 = I["rail_x1"] + I["front_wall"]
    x0 = I["rail_x1"] - (I["guide_len"] - I["front_wall"])
    bolt_x = (x0 + 14, x1 - 14)
    lock_gap_to_slot = abs(I["lock_x"] - bolt_x[0]) - I["lock_d"] / 2 - I["slot_w"] / 2
    lock_gap_to_pocket = abs(I["lock_x"] - bolt_x[0]) - I["lock_d"] / 2 - I["pocket_w"] / 2
    lock_z = -h / 2
    return {
        "rail_tip_width_mm": round(tip, 3),
        "flank_gap_horizontal_at_root_mm": round(gap_root, 3),
        "flank_gap_horizontal_at_rail_tip_mm": round(gap_tip, 3),
        "flank_gap_normal_at_root_mm": round(gap_root * cosf, 3),
        "flank_gap_normal_at_rail_tip_mm": round(gap_tip * cosf, 3),
        "intended_clearance_per_flank_mm": g,
        "guide_outer_wall_y_mm": outer,
        "m6_slot_y_range_mm": slot,
        "m6_slot_breaks_outer_wall_by_mm": round(max(0.0, slot[1] - outer), 3),
        "head_pocket_y_range_mm": pocket,
        "head_pocket_breaks_outer_wall_by_mm": round(max(0.0, pocket[1] - outer), 3),
        "groove_edge_y_at_top_mm": round(groove_edge_top, 3),
        "groove_edge_y_at_pocket_floor_mm": round(groove_edge_pocket_floor, 3),
        "groove_edge_y_at_bottom_mm": round(groove_edge_bottom, 3),
        "head_pocket_overlaps_groove_at_pocket_floor_mm": round(max(0.0, groove_edge_pocket_floor - pocket[0]), 3),
        "m6_slot_overlaps_groove_at_bottom_mm": round(max(0.0, groove_edge_bottom - slot[0]), 3),
        "bolt_x_mm": bolt_x,
        "lock_x_mm": I["lock_x"],
        "lock_z_mm": lock_z,
        "lock_hole_clearance_to_m6_slot_in_x_mm": round(lock_gap_to_slot, 3),
        "lock_hole_clearance_to_head_pocket_in_x_mm": round(lock_gap_to_pocket, 3),
        "lock_hole_inside_pocket_depth": bool(-I["pocket_d"] <= lock_z <= 0),
    }


class Section:
    """Rasterised tower cross-section at height z (mm), following pod_cad.py::tower()."""
    dx = 0.1

    def __init__(self):
        self.x0, self.t, self.T = P["tower_x"], P["tower_t"], P["plate_t"]
        self.face = self.x0 + self.t / 2
        self.px = self.face + P["pivot_ahead"]
        self.z0 = self.T + 5
        self.fy = P["tower_wid"] / 2 - P["flange_t"] / 2
        xs = np.arange(self.x0 - 16, self.face + P["flange_depth"] + 1, self.dx) + self.dx / 2
        ys = np.arange(-P["tower_wid"] / 2 - 1, P["tower_wid"] / 2 + 1, self.dx) + self.dx / 2
        self.X, self.Y = np.meshgrid(xs, ys, indexing="ij")

    def mask(self, z):
        X, Y, x0, t = self.X, self.Y, self.x0, self.t
        zq = max(z, self.z0 + 1e-6)
        hw, ft = P["tower_wid"] / 2, P["flange_t"]
        m = (np.abs(X - x0) <= t / 2) & (np.abs(Y) <= hw)
        fl = (X >= self.face) & (X <= self.face + P["flange_depth"]) & (np.abs(np.abs(Y) - self.fy) <= ft / 2)
        m |= fl
        if zq <= self.z0 + 55:
            xg = (x0 - t / 2) - 12.5 * (1 - (zq - self.z0) / 55)
            m |= (X >= xg) & (X <= x0 - t / 2) & (np.abs(np.abs(Y) - self.fy) <= ft / 2)
        for h, a0, a1 in ((P["cam_h"], -35, 5), (P["luna_h"], -20, 10)):
            if abs(zq - h) < 1.7:
                m &= ~(np.abs(X - self.px) < math.sqrt(1.7 ** 2 - (zq - h) ** 2))
            for a in range(a0, a1 + 1, 3):
                cx = self.px + P["lock_r"] * math.sin(math.radians(a))
                cz = h - P["lock_r"] * math.cos(math.radians(a))
                if abs(zq - cz) < 1.7:
                    m &= ~(np.abs(X - cx) < math.sqrt(1.7 ** 2 - (zq - cz) ** 2))
        if abs(zq - (self.T + 40)) <= 14:
            m &= ~((np.abs(X - x0) <= 10) & (np.abs(Y) <= 12))
        for dy in (-11.5, 11.5):
            for dz in (-11.5, 11.5):
                d = zq - (self.T + 85 + dz)
                if abs(d) < 1.1:
                    m &= ~((np.abs(Y - dy) < math.sqrt(1.1 ** 2 - d ** 2)) & (X <= x0 + 30))
        if abs(zq - (self.T + 85 + 11.8)) <= 2.5:
            m &= ~((np.abs(X - x0) <= 10) & (np.abs(Y) <= 6.5))
        return m

    def props(self, z):
        m = self.mask(z)
        da = self.dx ** 2
        A = m.sum() * da
        xc = self.X[m].mean()
        dxs, ys = self.X[m] - xc, self.Y[m]
        return {"z": z, "area_mm2": A, "centroid_x_mm": xc, "I_fore_aft_mm4": float((dxs ** 2).sum() * da),
                "I_lateral_mm4": float((ys ** 2).sum() * da), "c_fore_aft_mm": float(np.abs(dxs).max()),
                "c_lateral_mm": float(np.abs(ys).max())}


def moment_per_g(z):
    """N*mm per 1 g at height z. Same masses/positions as the 2026-11-23 hand-calc; fixed at z=0."""
    w = M_TOWER / L
    return G0 * (M_CAM * max(Z_CAM - z, 0) + M_LUNA * max(Z_LUNA - z, 0) + w * (L - z) ** 2 / 2)


def tower_check():
    s = Section()
    zs = np.arange(0.5, Z_CAM, 1.0)
    pr = [s.props(float(z)) for z in zs]
    M = np.array([moment_per_g(z) for z in zs])
    out = {}
    for axis, Ik, ck in (("fore_aft", "I_fore_aft_mm4", "c_fore_aft_mm"), ("lateral", "I_lateral_mm4", "c_lateral_mm")):
        Iz = np.array([p[Ik] for p in pr])
        c = np.array([p[ck] for p in pr])
        sig = M * c / Iz
        k = int(sig.argmax())
        slope = float((M / (E_MPA * Iz)).sum() * 1.0)
        out[axis] = {"critical_z_mm": float(zs[k]), "I_at_critical_mm4": round(float(Iz[k]), 0), "sweep": [
            {"g": a, "sigma_max_MPa": round(float(sig[k]) * a, 3), "safety_factor": round(STRENGTH_MPA / (float(sig[k]) * a), 1),
             "slope_at_camera_deg": round(math.degrees(slope) * a, 4)} for a in G_SWEEP]}
    # method check: reproduces the old plate result with the old section
    Iold = 50 * 5 ** 3 / 12
    old_slope = float((M / (E_MPA * Iold)).sum())
    out["method_check_old_plate"] = {"sigma_1g_MPa": round(moment_per_g(0) * 2.5 / Iold, 3),
                                     "slope_1g_deg": round(math.degrees(old_slope), 3), "published": {"sigma_1g_MPa": 0.76, "slope_1g_deg": 0.51}}
    # raster check against the exact channel at a clean height
    b, tw, d, tf = P["tower_wid"], P["tower_t"], P["flange_depth"], P["flange_t"]
    rects = [(tw * b, 0.0, b * tw ** 3 / 12)] + [(d * tf, tw / 2 + d / 2, tf * d ** 3 / 12)] * 2
    A = sum(r[0] for r in rects); xc = sum(r[0] * r[1] for r in rects) / A
    exact = sum(r[2] + r[0] * (r[1] - xc) ** 2 for r in rects)
    out["raster_check_z130"] = {"exact_channel_I_fore_aft_mm4": round(exact, 0), "raster_mm4": round(s.props(130.0)["I_fore_aft_mm4"], 0)}
    out["sections"] = [{k: (round(v, 2) if isinstance(v, float) else v) for k, v in s.props(z).items()} for z in (40.0, 80.0, 130.0, 150.0)]
    return out


if __name__ == "__main__":
    rep = {"status": "CALCULATED, CadQuery not available; not CAD-kernel verified, not FEA",
           "interface": interface_checks(), "tower": tower_check()}
    if os.path.exists(OUT):
        raise SystemExit("refusing to overwrite " + OUT)
    json.dump(rep, open(OUT, "w"), indent=1)
    print(json.dumps(rep, indent=1))
