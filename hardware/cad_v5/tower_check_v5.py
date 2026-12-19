"""tower_check_v5.py - quasi-static tower cantilever check from the CAD sections in out/v5_report.json.

Status: CALCULATED from assumed geometry and masses. Not FEA, nothing measured.
Inputs (masses, positions, E, strength, g sweep): review/plan_W10/POD_MASS_AND_TOWER_HANDCALC_2026-11-23.md section 2.
Bound: the WEAKEST of the four CAD sections is used over the whole height with the base moment, so the stress and slope
are conservative for tower bending. Excluded: foot/M3 joint compliance, torsion, bracket compliance, vibration, creep, heat.
Run: python tower_check_v5.py  -> out/tower_check_v5.json
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
E, STRENGTH, G0 = 2150.0, 32.4, 9.81
M_CAM, Z_CAM, M_LUNA, Z_LUNA, M_TOWER, L = 0.0222, 160.0, 0.0203, 112.0, 0.1188, 175.0


def moment_per_g(z):
    return G0 * (M_CAM * max(Z_CAM - z, 0) + M_LUNA * max(Z_LUNA - z, 0) + M_TOWER / L * (L - z) ** 2 / 2)


def main():
    rep = json.load(open(os.path.join(HERE, "out", "v5_report.json")))
    sec = rep["tower_sections"]
    n = 1600
    dz = Z_CAM / n
    integral = sum(moment_per_g((k + 0.5) * dz) * dz for k in range(n))
    out = {"status": "CALCULATED, not FEA", "source_sections": "hardware/cad_v5/out/v5_report.json (CadQuery " + rep["cadquery"] + ")",
           "base_moment_per_g_Nmm": round(moment_per_g(0), 2), "cases": {}}
    for name, ik, ck in (("fore_aft", "Iyy_fore_aft_mm4", "c_fore_aft_mm"), ("lateral", "Ixx_lateral_mm4", "c_lateral_mm")):
        weak = min(sec, key=lambda s: s[ik])
        sig1 = max(moment_per_g(0) * s[ck] / s[ik] for s in sec)
        slope1 = math.degrees(integral / (E * weak[ik]))
        out["cases"][name] = {"weakest_section_z_mm": weak["z"], "I_min_mm4": weak[ik], "sweep": [
            {"g": a, "sigma_bound_MPa": round(sig1 * a, 3), "safety_factor": round(STRENGTH / (sig1 * a), 1),
             "slope_at_camera_deg": round(slope1 * a, 4)} for a in (1, 2, 3, 5)]}
    json.dump(out, open(os.path.join(HERE, "out", "tower_check_v5.json"), "w"), indent=1)
    print(json.dumps(out))


if __name__ == "__main__":
    main()
