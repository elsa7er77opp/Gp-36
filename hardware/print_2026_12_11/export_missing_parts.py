"""export_missing_parts.py - 2026-12-11 (Claude chat, owner request Ahmed: print files for the pod).
cam_bracket, luna_bracket and imu_plate_L/R had no STL/STEP in hardware/cad_v5_3/out/.
This builds the UNCHANGED v5.3 pod (pod_v5_3.build_pod) and exports these 4 parts only, into PRINT_2026-12-11/.
The two tilt brackets are built at tilt 0 (print pose; the tilt is set on the tower arc at assembly, it does not change
the bracket shape). Every part is moved so its lowest point sits on Z = 0. Older folders are not written.
Run from hardware/print_2026_12_11:  python export_missing_parts.py  <out_dir>
"""
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cad_v5_3"))
import pod_v5_3 as P3  # noqa: E402

cq, V4 = P3.cq, P3.V4
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)


def to_bed(w):
    bb = w.val().BoundingBox()
    return w.translate((-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))


def info(w, dens=1.24):
    s = w.val()
    bb = s.BoundingBox()
    v = s.Volume() / 1000.0
    return {"volume_cm3": round(v, 2), "mass_100pct_g": round(v * dens, 1),
            "bbox_mm": [round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)], "valid": bool(s.isValid())}


# 1) normal build -> volumes to compare with v5_3_report.json
_, parts_ref, _ = P3.build_pod(optional=False)
ref = {n: info(parts_ref[n]) for n in ("cam_bracket", "luna_bracket", "imu_plate_L", "imu_plate_R")}

# 2) same build with both tilts = 0 (print pose)
saved = {k: V4.PARAMS[k] for k in ("cam_tilt", "luna_tilt")}
V4.PARAMS.update({"cam_tilt": 0.0, "luna_tilt": 0.0})
_, parts0, _ = P3.build_pod(optional=False)
V4.PARAMS.update(saved)

res = {}
for n in ("cam_bracket", "luna_bracket", "imu_plate_L", "imu_plate_R"):
    w = to_bed(parts0[n])
    cq.exporters.export(w, os.path.join(OUT, n + ".step"))
    cq.exporters.export(w, os.path.join(OUT, n + ".stl"), tolerance=0.05, angularTolerance=0.2)
    res[n] = {"print_pose": info(w), "assembly_pose": ref[n]}
json.dump({"tilts_used_in_assembly_deg": saved, "parts": res}, open(os.path.join(OUT, "export_missing_parts.json"), "w"),
          indent=1)
print(json.dumps(res, indent=1))
