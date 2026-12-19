"""make_dxf_drawings.py - 2026-12-11 (Claude chat, owner request Ahmed).
2D DXF drawing (front / top / side, hidden lines dashed, overall dimensions) for each STEP part, plus a PNG preview
of every DXF so it can be checked by eye. Reads STEP files, writes only into the given output folder.
Units mm, model frame of CAD v5.3: Z up, +X forward (camera side). First angle layout: plan under the front view,
view from the left placed on the right.
Usage: python make_dxf_drawings.py <step_dir> <dxf_dir> <png_dir> part1 part2 ...
"""
import os
import sys

import cadquery as cq
import ezdxf
import matplotlib
from ezdxf.addons.drawing import Frontend, RenderContext
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from OCP.BRepLib import BRepLib
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# view name -> (viewer direction, image x axis); checked on the PNG previews (Z must point up in front/side)
VIEWS = {"FRONT (from +X)": ((1, 0, 0), (0, 1, 0)),
         "TOP": ((0, 0, 1), (1, 0, 0)),
         "SIDE (from +Y)": ((0, 1, 0), (-1, 0, 0))}


def hlr(shape, vdir, xdir):
    algo = HLRBRep_Algo()
    algo.Add(shape.wrapped)
    algo.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*vdir), gp_Dir(*xdir))))
    algo.Update()
    algo.Hide()
    h = HLRBRep_HLRToShape(algo)
    out = {"vis": [], "hid": []}
    for key, comps in (("vis", (h.VCompound(), h.Rg1LineVCompound(), h.OutLineVCompound())),
                       ("hid", (h.HCompound(), h.OutLineHCompound()))):
        for c in comps:
            if c is None or c.IsNull():
                continue
            BRepLib.BuildCurves3d_s(c, 1e-6)
            for e in cq.Shape.cast(c).Edges():
                pts = [(p.x, p.y) for p in e.positions([i / 40 for i in range(41)])] if e.geomType() != "LINE" \
                    else [(e.startPoint().x, e.startPoint().y), (e.endPoint().x, e.endPoint().y)]
                out[key].append(pts)
    return out


def bbox2d(lines):
    xs = [p[0] for l in lines for p in l]
    ys = [p[1] for l in lines for p in l]
    return min(xs), min(ys), max(xs), max(ys)


def drawing(step_path, dxf_path, png_path, title_lines):
    shape = cq.importers.importStep(step_path).val()
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    doc.layers.add("VISIBLE", color=7)
    doc.layers.add("HIDDEN", color=8, linetype="DASHED")
    doc.layers.add("DIM", color=1)
    doc.layers.add("TEXT", color=7)
    msp = doc.modelspace()
    views = {n: hlr(shape, *v) for n, v in VIEWS.items()}
    bbs = {n: bbox2d(v["vis"] + v["hid"]) for n, v in views.items()}
    gap = 35.0
    fw, fh = bbs["FRONT (from +X)"][2] - bbs["FRONT (from +X)"][0], bbs["FRONT (from +X)"][3] - bbs["FRONT (from +X)"][1]
    tw, th = bbs["TOP"][2] - bbs["TOP"][0], bbs["TOP"][3] - bbs["TOP"][1]
    # origin (lower-left) of each view on the sheet
    org = {"FRONT (from +X)": (0.0, th + gap), "TOP": (0.0, 0.0), "SIDE (from +Y)": (max(fw, tw) + gap, th + gap)}
    dimst = {"dimtxt": 3.0, "dimasz": 2.5, "dimexe": 1.0, "dimexo": 1.0, "dimdec": 1}
    for n, v in views.items():
        x0, y0, x1, y1 = bbs[n]
        ox, oy = org[n]
        tr = lambda p: (p[0] - x0 + ox, p[1] - y0 + oy)  # noqa: E731
        for key, layer in (("hid", "HIDDEN"), ("vis", "VISIBLE")):
            for l in v[key]:
                msp.add_lwpolyline([tr(p) for p in l], dxfattribs={"layer": layer})
        w, h = x1 - x0, y1 - y0
        msp.add_text(n, height=3.5, dxfattribs={"layer": "TEXT"}).set_placement((ox, oy - 14))
        # overall width under the view, overall height on the left
        if w > 0.5:
            msp.add_linear_dim(base=(ox, oy - 7), p1=(ox, oy), p2=(ox + w, oy), text=f"{round(w, 1):g}", override=dimst,
                               dxfattribs={"layer": "DIM"}).render()
        if h > 0.5:
            msp.add_linear_dim(base=(ox - 7, oy), p1=(ox, oy), p2=(ox, oy + h), angle=90, text=f"{round(h, 1):g}", override=dimst,
                               dxfattribs={"layer": "DIM"}).render()
    # title block text
    tx = max(fw, tw) + gap
    ty = th - 4
    for i, t in enumerate(title_lines):
        msp.add_text(t, height=3.0 if i else 4.0, dxfattribs={"layer": "TEXT"}).set_placement((tx, ty - i * 6))
    doc.saveas(dxf_path)
    # preview PNG from the saved DXF (re-opened, so the file itself is checked)
    d2 = ezdxf.readfile(dxf_path)
    fig = plt.figure(figsize=(11, 8.5), dpi=110)
    ax = fig.add_axes([0, 0, 1, 1])
    ctx = RenderContext(d2)
    Frontend(ctx, MatplotlibBackend(ax)).draw_layout(d2.modelspace(), finalize=True)
    fig.savefig(png_path, facecolor="white")
    plt.close(fig)
    return {"entities": len(d2.modelspace()), "views": {n: [round(b[2] - b[0], 1), round(b[3] - b[1], 1)] for n, b in bbs.items()}}


if __name__ == "__main__":
    import json
    step_dir, dxf_dir, png_dir = sys.argv[1:4]
    meta = json.loads(os.environ.get("PART_META", "{}"))
    os.makedirs(dxf_dir, exist_ok=True)
    os.makedirs(png_dir, exist_ok=True)
    rep = {}
    for part in sys.argv[4:]:
        m = meta.get(part, {})
        title = [f"GP36 pod CAD v5.3 - {part}", f"Material: {m.get('mat', 'PLA')}   Qty: {m.get('qty', 1)}",
                 "Units: mm   Scale 1:1 (model space)   First angle", "Z up, +X forward (camera side)",
                 "PRELIMINARY - assumed dims, not measured", "Ahmed Elreefy  11/12/2026"]
        rep[part] = drawing(os.path.join(step_dir, part + ".step"), os.path.join(dxf_dir, part + ".dxf"),
                            os.path.join(png_dir, part + "_dxf_preview.png"), title)
        print(part, rep[part], flush=True)
    json.dump(rep, open(os.path.join(dxf_dir, "dxf_report.json"), "w"), indent=1)
