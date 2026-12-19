"""components.py (v3) - 3D models of the parts in the 29 Oct 2026 component sheet (Elreefy_Ahmed_23022692_Items_Sheet).

Every component is built in its own local frame (board/body bottom on z = 0, centred on x = y = 0, sensing face toward +X
for sensors) and returned as a Comp: a set of coloured pieces (PCB, metal, pins, plastic ...).

Two kinds of model:
  * DOWNLOADED (vendor_models/, see SOURCES.md): HC-SR04, GY-521, OLED 0.96", LM2596 - moved/rotated/coloured only.
  * MODELLED HERE in detail from datasheet dimensions: ESP32-CAM, TF-Luna (Benewake datasheet A05 Fig. 1), ESP32 DevKit V1,
    L298N, 1000 uF capacitor, KF301 screw terminal, 7 x 9 cm perfboard, female headers, nylon standoffs, M3 fasteners.
Internal layouts (chip, connector, button positions) are ILLUSTRATIVE; outer sizes and mounting holes follow SOURCES.
"""
from __future__ import annotations

import os
import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
VENDOR = os.path.join(HERE, "vendor_models")
CACHE = os.path.join(VENDOR, "_cache")

SOURCES = {
    "esp32_cam": ("27 x 40.5 x 4.5 mm board", "AI-Thinker ESP32-CAM spec (DFRobot DFR0602 wiki); layout illustrative"),
    "tf_luna": ("body 26.5 x 19 x 12; 35 x 21.25 x 13.5 overall; 2 x 2.2 mm holes 30.5 apart; 2 x 10.5 mm lenses 10.5 apart",
                "Benewake TF-Luna datasheet A05, Figure 1"),
    "hc_sr04": ("downloaded model (Tinkerforge KiCad library); 45 x 20 PCB, transducers 26 mm apart", "vendor_models/SOURCES.md"),
    "devkit": ("51.8 x 28.2 mm board, 2.8 mm holes 43.9 x 23.8 mm (user measurement)", "Fritzing forum, DOIT ESP32 DevKit V1"),
    "gy521": ("downloaded model (GrabCAD via usini); 20.5 x 16 mm, holes 16 mm apart in the model (supplier pages: 15.5)", "vendor_models/SOURCES.md"),
    "l298n": ("43 x 43 x 27 mm; 4 x 3 mm holes 37 mm apart", "supplier pages; Infusion Systems product page"),
    "lm2596": ("downloaded model; 43.6 x 21.3 mm; 2 x 3.2 mm diagonal holes 30.48 x 16.5 mm (from the model)", "vendor_models/SOURCES.md"),
    "oled": ("downloaded model; 25.4 x 26.2 mm PCB; hole positions ASSUMED", "vendor_models/SOURCES.md"),
}

ROLE_COLOR = {           # role -> RGB (0-1); the part of a role name after ':' only makes it unique
    "pcb_blue": (0.10, 0.28, 0.62), "pcb_red": (0.62, 0.10, 0.10), "pcb_black": (0.09, 0.09, 0.10),
    "pcb_green": (0.16, 0.42, 0.20), "metal": (0.78, 0.78, 0.80), "pins": (0.85, 0.68, 0.22),
    "black": (0.12, 0.12, 0.13), "white": (0.93, 0.93, 0.90), "glass": (0.04, 0.04, 0.08), "lens": (0.25, 0.10, 0.18),
    "terminal": (0.12, 0.42, 0.85), "nylon": (0.93, 0.92, 0.86), "screw": (0.35, 0.36, 0.38), "copper": (0.80, 0.50, 0.20),
    "led_red": (0.90, 0.10, 0.10), "smd": (0.55, 0.50, 0.42), "pot": (0.15, 0.35, 0.85), "inductor": (0.22, 0.22, 0.24),
    "cap_sleeve": (0.10, 0.10, 0.16), "cap_stripe": (0.70, 0.72, 0.76),
}


def role_color(role):
    return ROLE_COLOR.get(role.split(":")[0], (0.3, 0.3, 0.33))


class Comp:
    """A component made of coloured pieces (role -> Workplane). translate/rotate act on all pieces."""

    def __init__(self, pieces):
        self.pieces = dict(pieces)

    def translate(self, v):
        return Comp({k: w.translate(v) for k, w in self.pieces.items()})

    def rotate(self, a, b, ang):
        return Comp({k: w.rotate(a, b, ang) for k, w in self.pieces.items()})

    def val(self):
        return cq.Compound.makeCompound([w.val() for w in self.pieces.values()])


def _box(x, y, z, c=(0, 0, 0)):
    return cq.Workplane("XY").box(x, y, z).translate(c)


def _bx(x0, x1, y0, y1, z0, z1):
    """Box from coordinate ranges."""
    return _box(x1 - x0, y1 - y0, z1 - z0, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def _cyl_x(d, length, c):
    """Cylinder with its axis along +X starting at c[0]."""
    return cq.Workplane("YZ").circle(d / 2).extrude(length).translate(c)


def _cyl_y(d, length, c):
    """Cylinder with its axis along -Y starting at c[1] (XZ workplane normal is -Y)."""
    return cq.Workplane("XZ").circle(d / 2).extrude(length).translate(c)


def _cyl_z(d, h, c):
    return cq.Workplane("XY").circle(d / 2).extrude(h).translate(c)


def _union(*ws):
    out = None
    for w in ws:
        out = w if out is None else out.union(w)
    return out


# ------------------------------------------------------------------ downloaded models
def _vendor(fname, transform, splitter):
    """Load a downloaded STEP, apply `transform` (Workplane -> Workplane), split into coloured pieces; cached as BREP."""
    os.makedirs(CACHE, exist_ok=True)
    stem = os.path.splitext(fname)[0]
    idx = os.path.join(CACHE, stem + ".roles")
    if os.path.exists(idx):
        roles = open(idx).read().split()
        return Comp({r: cq.Workplane("XY").add(cq.Shape.importBrep(os.path.join(CACHE, f"{stem}__{r.replace(':', '_')}.brep")))
                     for r in roles})
    wp = transform(cq.importers.importStep(os.path.join(VENDOR, fname)))
    pieces = splitter(wp)
    for r, w in pieces.items():
        w.val().exportBrep(os.path.join(CACHE, f"{stem}__{r.replace(':', '_')}.brep"))
    open(idx, "w").write(" ".join(pieces))
    return Comp(pieces)


def _group(solids):
    return cq.Workplane("XY").add(cq.Compound.makeCompound(solids))


def _split_by_rules(wp, rules, default):
    """rules: list of (role, predicate(bbox, volume)); first match wins; the largest solid is the PCB (rules[0])."""
    sol = sorted(wp.solids().vals(), key=lambda v: -v.Volume())
    out = {rules[0][0]: [sol[0]]}
    for s in sol[1:]:
        bb, v = s.BoundingBox(), s.Volume()
        role = next((r for r, f in rules[1:] if f(bb, v)), default)
        out.setdefault(role, []).append(s)
    return {r: _group(v) for r, v in out.items()}


def hc_sr04():
    """Downloaded (Tinkerforge). Local frame: PCB back on x = 0, transducers toward +X, PCB 45 (Y) x 20 (Z) from z = 0."""
    def tf(w):
        return w.rotate((0, 0, 0), (0, 0, 1), 90).translate((0.8, 0, -0.4))

    def split(w):
        s = w.val()
        pins = s.intersect(cq.Solid.makeBox(60, 60, 12, cq.Vector(-30, -30, -12)))
        cans = None
        for y in (-13, 13):
            c = cq.Solid.makeCylinder(8.6, 20, cq.Vector(0.85, y, 10), cq.Vector(1, 0, 0))
            cans = c if cans is None else cans.fuse(c)
        can_part = s.intersect(cans)
        rest = s.cut(cans).cut(cq.Solid.makeBox(60, 60, 12, cq.Vector(-30, -30, -12)))
        return {"pcb_blue": cq.Workplane("XY").add(rest), "metal": cq.Workplane("XY").add(can_part),
                "pins": cq.Workplane("XY").add(pins)}
    return _vendor("HC-SR04_Tinkerforge.step", tf, split)


def gy521():
    """Downloaded (usini / GrabCAD). PCB bottom on z = 0; mounting holes moved to y = +5 (sheet frame)."""
    rules = [("pcb_blue", None),
             ("pins", lambda bb, v: bb.zmax <= 1.55 and v < 6),            # plated rings inside the PCB
             ("black", lambda bb, v: v > 10)]
    return _vendor("MPU_6050_usini.step", lambda w: w.translate((0, -0.75, 1.5)),
                   lambda w: _split_by_rules(w, rules, "smd"))


def oled():
    """Downloaded (the-this-pointer). Faces +Z here; turned to face -X on the tower back."""
    rules = [("pcb_blue", None),
             ("glass", lambda bb, v: bb.xlen > 15 and bb.zmin >= 1.4),
             ("black", lambda bb, v: v > 5)]
    return _vendor("OLED_0.96_the-this-pointer.step", lambda w: w, lambda w: _split_by_rules(w, rules, "smd"))


def lm2596():
    """Downloaded (YAAJ). Centred; mounting holes (3.2 mm) at (-15.24, +8.25) and (+15.24, -8.25)."""
    rules = [("pcb_blue", None),
             ("inductor", lambda bb, v: 10 < bb.xlen < 14 and 10 < bb.ylen < 14 and bb.zlen > 5),
             ("cap_sleeve", lambda bb, v: 7 < bb.xlen < 9 and bb.zlen > 12),
             ("pot", lambda bb, v: bb.zlen > 9 and v > 200),
             ("black", lambda bb, v: v > 100),
             ("metal", lambda bb, v: v < 1.5)]
    return _vendor("LM2596_YAAJ.step", lambda w: w.translate((-20.32, 8.89, 0)), lambda w: _split_by_rules(w, rules, "smd"))


# ------------------------------------------------------------------ modelled here
def esp32_cam():
    """AI-Thinker ESP32-CAM. Board vertical: PCB back on x = 0, 27 (Y) x 40.5 (Z); camera + lens toward +X near the top."""
    pcb = _bx(0, 1.6, -13.5, 13.5, 0, 40.5)
    ant = None                                                        # PCB antenna meander (copper) at the top end
    for i in range(6):
        y0 = -9 + i * 3.2
        seg = _union(_bx(1.6, 1.7, y0, y0 + 0.6, 36.5, 40.0), _bx(1.6, 1.7, y0, y0 + 3.2, 39.4 if i % 2 == 0 else 36.5, (39.4 if i % 2 == 0 else 36.5) + 0.6))
        ant = seg if ant is None else ant.union(seg)
    shield = _bx(1.6, 4.1, -8.5, 8.5, 16.5, 35.0)                       # ESP32-S module can
    cam_body = _bx(4.1, 6.6, -4.25, 4.25, 27.25, 35.75)                  # OV2640 module on the can
    holder = _cyl_x(8.0, 2.0, (6.6, 0, 31.5))
    barrel = _cyl_x(6.5, 2.0, (8.6, 0, 31.5))
    glass = _cyl_x(4.5, 0.2, (10.6, 0, 31.5))
    sd = _bx(1.6, 3.4, -7.0, 7.0, 1.0, 15.0)                             # microSD socket
    fpc = _bx(1.6, 2.8, -6.0, 6.0, 14.8, 16.3)                           # camera FPC connector
    led = _bx(1.6, 2.6, -12.5, -9.5, 11.0, 14.0)                         # flash LED
    hdr = _union(*[_bx(-2.5, 0, y - 1.25, y + 1.25, 1.5, 21.82) for y in (-11.43, 11.43)])
    pins = _union(*[_bx(-6.0, 0, y - 0.32, y + 0.32, 2.66 + k * 2.54 - 0.32, 2.66 + k * 2.54 + 0.32)
                    for y in (-11.43, 11.43) for k in range(8)])
    rst = _bx(-1.5, 0, 2.0, 6.0, 30.0, 33.0)                             # reset button (back)
    reg = _bx(-1.6, 0, -6.0, 0.5, 27.0, 30.5)                            # regulator (back)
    return Comp({"pcb_black": pcb, "copper": ant, "metal": shield.union(sd), "black": cam_body.union(holder).union(barrel).union(fpc).union(reg),
                 "lens": glass, "white": led, "black:hdr": hdr, "pins": pins, "metal:rst": rst})


def tf_luna():
    """Benewake TF-Luna (datasheet A05 Fig. 1). Back on x = 0, length 35 along Z (centre z = 17.5), lenses toward +X."""
    zc = 17.5
    body = _bx(1.5, 13.5, -10.625, 8.375, zc - 13.25, zc + 13.25).edges("|X").fillet(1.5)
    ears = (cq.Workplane("YZ").center(-1.125, zc).rect(4.5, 30.5).extrude(2.0)
            .union(cq.Workplane("YZ").center(-1.125, zc - 15.25).circle(2.25).extrude(2.0))
            .union(cq.Workplane("YZ").center(-1.125, zc + 15.25).circle(2.25).extrude(2.0)))
    for z in (zc - 15.25, zc + 15.25):
        ears = ears.cut(cq.Workplane("YZ").center(-1.125, z).circle(1.1).extrude(5, both=True))
    pcb = _bx(0, 1.5, -10.0, 7.8, zc - 12.75, zc + 12.75)
    bezels = _union(*[_cyl_x(10.5, 0.5, (13.5, -1.125, zc + dz)) for dz in (-5.25, 5.25)])
    lenses = _union(*[_cyl_x(8.0, 0.3, (13.5, -1.125, zc + dz)) for dz in (-5.25, 5.25)])
    bezels = bezels.cut(_union(*[_cyl_x(8.0, 1.0, (13.4, -1.125, zc + dz)) for dz in (-5.25, 5.25)]))
    conn = _bx(1.5, 8.3, 8.375, 10.625, zc - 5.25, zc + 5.25)            # GH1.25 6-pin connector bump (21.25 overall)
    return Comp({"black": body.union(ears).union(bezels), "pcb_green": pcb, "lens": lenses, "white": conn})


def devkit():
    """DOIT ESP32 DevKit V1 (30 pins). PCB 51.8 (X) x 28.2 (Y), bottom on z = 0; 2 x 15 pins 25.4 mm apart pointing down."""
    pcb = _bx(-25.9, 25.9, -14.1, 14.1, 0, 1.6)
    for x in (-21.95, 21.95):
        for y in (-11.9, 11.9):
            pcb = pcb.cut(_cyl_z(2.8, 5, (x, y, -1)))
    mod_pcb = _bx(0.4, 25.9, -9.0, 9.0, 1.6, 2.4)                        # ESP-WROOM-32 module
    shield = _bx(1.2, 18.8, -8.0, 8.0, 2.4, 5.2)
    ant = _union(*[_bx(19.6 + i * 1.0, 20.1 + i * 1.0, -7.0, 7.0, 2.4, 2.45) for i in range(0, 6, 2)])
    usb = _bx(-26.9, -21.4, -3.75, 3.75, 1.6, 4.4)
    btn_base = _union(*[_bx(-24.5, -18.5, y - 1.75, y + 1.75, 1.6, 3.1) for y in (-7.6, 7.6)])
    btn_top = _union(*[_cyl_z(2.0, 0.8, (-21.5, y, 3.1)) for y in (-7.6, 7.6)])
    chips = _union(_bx(-14.5, -9.5, -2.5, 2.5, 1.6, 2.5), _bx(-15.25, -8.75, 5.5, 9.0, 1.6, 3.2))   # CP2102, AMS1117
    leds = _union(_bx(-6.0, -4.4, -11.0, -10.2, 1.6, 2.2), _bx(-3.0, -1.4, -11.0, -10.2, 1.6, 2.2))
    hdr = _union(*[_bx(-19.05, 19.05, y - 1.25, y + 1.25, -2.5, 0) for y in (-12.7, 12.7)])
    pins = _union(*[_bx(x - 0.32, x + 0.32, y - 0.32, y + 0.32, -8.5, 2.5)
                    for y in (-12.7, 12.7) for x in [-17.78 + k * 2.54 for k in range(15)]])
    return Comp({"pcb_black": pcb, "pcb_black:mod": mod_pcb, "metal": shield.union(usb).union(btn_base), "copper": ant,
                 "black": chips.union(btn_top), "led_red": leds, "black:hdr": hdr, "pins": pins})


def female_headers_devkit():
    """Two 1 x 15 female headers (2.54 pitch, 8.5 high, rows 25.4 apart) with sockets for the DevKit pins."""
    m = _union(*[_bx(-19.05, 19.05, y - 1.25, y + 1.25, 0, 8.5) for y in (-12.7, 12.7)])
    for y in (-12.7, 12.7):
        for k in range(15):
            m = m.cut(_bx(-17.78 + k * 2.54 - 0.5, -17.78 + k * 2.54 + 0.5, y - 0.5, y + 0.5, 1.5, 9))
    return Comp({"black": m})


def perfboard():
    """7 x 9 cm perfboard: 24 x 32 holes (1.0 mm, 2.54 pitch), 4 corner holes (3 mm) at +-32 / +-42."""
    pts = [(-29.21 + i * 2.54, -39.37 + j * 2.54) for i in range(24) for j in range(32)]
    b = (cq.Workplane("XY").box(70, 90, 1.6).translate((0, 0, 0.8))
         .faces(">Z").workplane().pushPoints(pts).hole(1.0)
         .faces(">Z").workplane().pushPoints([(x, y) for x in (-32, 32) for y in (-42, 42)]).hole(3.0))
    return Comp({"pcb_green": b})


def l298n():
    """L298N dual H-bridge module: red PCB 43 x 43, 4 x 3 mm holes 37 mm apart, heatsink, Multiwatt15 chip, 3 blue terminals."""
    pcb = _bx(-21.5, 21.5, -21.5, 21.5, 0, 1.6)
    for x in (-18.5, 18.5):
        for y in (-18.5, 18.5):
            pcb = pcb.cut(_cyl_z(3.0, 5, (x, y, -1)))
    hs = _bx(-11.5, 11.5, -4.0, 12.0, 1.6, 27.0)
    for i in range(6):                                                   # fins on the back of the heatsink
        x = -10.0 + i * 4.0
        hs = hs.cut(_bx(x, x + 2.0, 3.0, 12.5, 6.0, 27.5))
    chip = _bx(-10.0, 10.0, -9.0, -4.0, 9.0, 19.0)
    legs = _union(*[_bx(-8.9 + k * 1.27 - 0.3, -8.9 + k * 1.27 + 0.3, (-7.5 if k % 2 else -5.5) - 0.25, (-7.5 if k % 2 else -5.5) + 0.25, 1.6, 9.0)
                    for k in range(15)])
    term = _union(kf301(2).rotate((0, 0, 0), (0, 0, 1), -90).translate((-16.0, 6.0, 1.6)).pieces["terminal"],
                  kf301(2).rotate((0, 0, 0), (0, 0, 1), 90).translate((16.0, 6.0, 1.6)).pieces["terminal"],
                  kf301(3).translate((0, -15.0, 1.6)).pieces["terminal"])
    screws = _union(kf301(2).rotate((0, 0, 0), (0, 0, 1), -90).translate((-16.0, 6.0, 1.6)).pieces["metal"],
                    kf301(2).rotate((0, 0, 0), (0, 0, 1), 90).translate((16.0, 6.0, 1.6)).pieces["metal"],
                    kf301(3).translate((0, -15.0, 1.6)).pieces["metal"])
    hdr = _bx(8.5 - 1.27, 8.5 + 5 * 2.54 + 1.27, -13.75, -11.25, 1.6, 4.1)
    pins = _union(*[_bx(8.5 + k * 2.54 - 0.32, 8.5 + k * 2.54 + 0.32, -12.82, -12.18, 1.6, 10.0) for k in range(6)])
    reg = _bx(-18.25, -11.75, -5.5, 0.5, 1.6, 3.9)
    caps = _union(_cyl_z(6.3, 11.0, (-17.0, -10.0, 1.6)), _cyl_z(6.3, 11.0, (17.0, -6.0, 1.6)))
    led = _bx(11.0, 13.0, -19.5, -18.5, 1.6, 2.4)
    return Comp({"pcb_red": pcb, "black": hs.union(chip).union(reg).union(hdr), "metal": legs.union(screws), "terminal": term,
                 "pins": pins, "cap_sleeve": caps, "led_red": led})


def kf301(n=2):
    """KF301 screw terminal, 5.08 mm pitch, n poles; wire entries on the -Y face; centred, bottom on z = 0."""
    w = 5.08 * n
    body = _bx(-w / 2, w / 2, -3.8, 3.8, 0, 10.0)
    xs = [-w / 2 + 2.54 + k * 5.08 for k in range(n)]
    for x in xs:
        body = body.cut(_cyl_z(4.0, 3.0, (x, 0.8, 7.5)))                 # screw well
        body = body.cut(_bx(x - 1.75, x + 1.75, -4.0, 0.0, 2.0, 5.5))     # wire entry
    screws = _union(*[_cyl_z(3.6, 1.2, (x, 0.8, 7.5)).cut(_bx(x - 1.8, x + 1.8, 0.5, 1.1, 8.2, 9.0)) for x in xs])
    return Comp({"terminal": body, "metal": screws})


def screw_terminal_2p():
    return kf301(2)


def capacitor_1000uf():
    """1000 uF / 16 V radial electrolytic, 10 x 17 mm (typical size - MEASURE)."""
    sleeve = _cyl_z(10.0, 16.7, (0, 0, 0))
    stripe = sleeve.intersect(_bx(3.4, 6, -6, 6, -1, 18))
    top = _cyl_z(9.4, 0.3, (0, 0, 16.7)).cut(_bx(-0.3, 0.3, -4, 4, 16.85, 17.1)).cut(_bx(-4, 4, -0.3, 0.3, 16.85, 17.1))
    return Comp({"cap_sleeve": sleeve.cut(_bx(3.4, 6, -6, 6, -1, 18)), "cap_stripe": stripe, "metal": top})


# ------------------------------------------------------------------ fasteners
def m3_screw_z(length):
    """M3 socket-head cap screw, head on top (z = 0 .. 3), shank downward (z = 0 .. -length)."""
    head = _cyl_z(5.5, 3.0, (0, 0, 0)).cut(cq.Workplane("XY").polygon(6, 2.9).extrude(2.0).translate((0, 0, 1.0)))
    shank = _cyl_z(3.0, length, (0, 0, -length))
    return head.union(shank)


def m3_nut_z():
    return cq.Workplane("XY").polygon(6, 6.35).extrude(2.4).faces(">Z").workplane().hole(3.0)


def m3_screw_side(side, length=8.0):
    """M3 x length screw along Y through a tower flange into a bracket insert. side = +1 (left, +Y) or -1.
    Built at the origin in X/Z; the caller moves it to the hole."""
    head = cq.Workplane("XZ").circle(2.75).extrude(3.0)                 # extrudes toward -Y: y 0..-3
    shank = cq.Workplane("XZ").circle(1.5).extrude(-length)             # y 0..+length
    m = head.union(shank)                                                # head at y<0, shank at y>0
    return m.translate((0, -25.0, 0)) if side < 0 else m.mirror("XZ").translate((0, 25.0, 0))


def standoff(h, d=5.5):
    """Nylon M3 hex standoff (5.5 mm across flats), h long, bottom on z = 0."""
    return cq.Workplane("XY").polygon(6, d / 0.866).extrude(h).faces(">Z").workplane().hole(2.5)
