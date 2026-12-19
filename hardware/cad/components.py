"""components.py - simplified 3D models of the parts in the 29 Oct 2026 component sheet (Elreefy_Ahmed_23022692_Items_Sheet).

Each model is built in its own local frame: board/body bottom on z = 0, centred on x = y = 0, sensing face toward +X.
Outer dimensions come from datasheets / supplier pages listed in SOURCES. Internal details (lens size, chip
positions, transducer spacing, hole positions) are ILLUSTRATIVE unless a source is given - measure the delivered parts.
"""
from __future__ import annotations

import cadquery as cq

SOURCES = {
    "esp32_cam": ("27 x 40.5 x 4.5 mm board", "AI-Thinker ESP32-CAM spec (e.g. DFRobot DFR0602 wiki)"),
    "tf_luna": ("35 x 21.25 x 13.5 mm", "Benewake TF-Luna product page (datasheet A05 lists height 12.5 mm)"),
    "hc_sr04": ("45 x 20 x 15 mm", "Elecfreaks HC-SR04 datasheet"),
    "devkit": ("51.8 x 28.2 mm board, 2.8 mm holes 43.9 mm apart (measured by a user)", "Fritzing forum, DOIT ESP32 DevKit V1"),
    "gy521": ("about 21 x 16 mm", "GY-521 supplier page (openelab)"),
    "l298n": ("43 x 43 x 27 mm", "L298N module supplier pages"),
    "lm2596": ("43.6 x 21 x 13-14 mm", "AZ-Delivery LM2596S datasheet / supplier pages"),
    "lm393": ("32 x 14 x 7 mm PCB, 5 mm slot, 3 mm hole", "LM393 speed sensor module (RobotShop WPSE347 page)"),
    "oled": ("27.3 x 27.8 mm (assumed, not sourced)", "typical 0.96 in 4-pin SSD1306 module - MEASURE"),
    "battery": ("18650 cell 18.6 x 65 mm; 2-cell holder 77 x 41 x 21 mm (holder assumed)", "18650 format; holder - MEASURE"),
}


def _box(x, y, z, c=(0, 0, 0)):
    return cq.Workplane("XY").box(x, y, z).translate(c)


def _cyl_x(d, length, c):
    """Cylinder with its axis along +X starting at c[0]."""
    return cq.Workplane("YZ").circle(d / 2).extrude(length).translate(c)


def _cyl_z(d, h, c):
    return cq.Workplane("XY").circle(d / 2).extrude(h).translate(c)


def esp32_cam():
    """Board 40.5 (Z, vertical when mounted) x 27 (Y) x 4.5 thick; camera + lens on the +X face near the top end."""
    pcb = _box(1.6, 27, 40.5, (0.8, 0, 20.25))
    shield = _box(3.0, 18, 25.5, (1.6 + 1.5, 0, 13.0))           # ESP32-S module can
    cam = _box(3.5, 8.5, 8.5, (1.6 + 1.75, 0, 40.5 - 9))           # OV2640 module
    lens = _cyl_x(7.0, 4.5, (1.6 + 3.5, 0, 40.5 - 9))
    pins = None
    for y in (-11.43, 11.43):                                       # 2 x 8 pins on the back
        p = _box(2.5, 2.5, 20.3, (-1.25, y, 10.2))
        pins = p if pins is None else pins.union(p)
    return pcb.union(shield).union(cam).union(lens).union(pins)


def tf_luna():
    """35 (Z, vertical) x 21.25 (Y) x 13.5 deep (X); emitter and receiver windows on +X."""
    body = _box(13.5, 21.25, 35, (6.75, 0, 17.5))
    for z in (10.0, 25.0):                                           # illustrative optical windows
        body = body.union(_cyl_x(7.0, 0.8, (13.5, 0, z)))
    return body


def hc_sr04():
    """PCB 45 (Y) x 20 (Z) facing +X; two transducers ~16 mm, ~26 mm apart (spacing illustrative)."""
    pcb = _box(1.6, 45, 20, (0.8, 0, 10))
    m = pcb
    for y in (-13, 13):
        m = m.union(_cyl_x(16, 13.4, (1.6, y, 10)))
    m = m.union(_box(2.5, 10.2, 8.5, (-1.25, 0, 3)))                 # 4-pin header on the back
    return m


def devkit():
    """DOIT ESP32 DevKit V1: board 51.8 (X) x 28.2 (Y) x 1.6, WROOM-32 can, micro-USB."""
    pcb = _box(51.8, 28.2, 1.6, (0, 0, 0.8))
    wroom = _box(25.5, 18, 3.1, (51.8 / 2 - 25.5 / 2 - 1, 0, 1.6 + 1.55))
    usb = _box(5.5, 7.5, 2.8, (-51.8 / 2 + 2.5, 0, 1.6 + 1.4))
    m = pcb.union(wroom).union(usb)
    for x in (-21.95, 21.95):
        for y in (-12.5, 12.5):
            m = m.cut(_cyl_z(2.8, 5, (x, y, -1)))
    return m


def female_headers_devkit():
    """Two 1x15 female headers (2.54 pitch, 8.5 high) holding the DevKit on the perfboard; rows 25.4 mm apart."""
    m = None
    for y in (-12.7, 12.7):
        h = _box(38.1, 2.5, 8.5, (0, y, 4.25))
        m = h if m is None else m.union(h)
    return m


def perfboard():
    return _box(70, 90, 1.6, (0, 0, 0.8))


def gy521():
    pcb = _box(21, 16, 1.6, (0, 0, 0.8))
    chip = _box(4, 4, 0.9, (0, 0, 1.6 + 0.45))
    for x in (-7.5, 7.5):                                            # hole spacing illustrative
        pcb = pcb.cut(_cyl_z(3.0, 5, (x, 5.5, -1)))
    return pcb.union(chip).union(_box(20.3, 2.5, 8.5, (0, -6.5, 1.6 + 4.25)))


def oled():
    """Faces -X when mounted on the tower back; built facing +Z here."""
    pcb = _box(27.3, 27.8, 1.2, (0, 0, 0.6))
    glass = _box(26.0, 19.0, 1.5, (0, -1.5, 1.2 + 0.75))
    return pcb.union(glass)


def l298n():
    pcb = _box(43, 43, 1.6, (0, 0, 0.8))
    hs = _box(23, 16, 25.4, (0, 10, 1.6 + 12.7))
    m = pcb.union(hs)
    for x, y in ((-17, -15), (-7, -15), (7, -15), (17, -15)):        # screw terminals (illustrative layout)
        m = m.union(_box(7.6, 10, 10, (x, y, 1.6 + 5)))
    return m


def lm2596():
    pcb = _box(43.6, 21, 1.6, (0, 0, 0.8))
    ind = _cyl_z(12.5, 7.5, (4, 0, 1.6))
    c1 = _cyl_z(8, 11.5, (-14, 4, 1.6))
    c2 = _cyl_z(8, 11.5, (15, 4, 1.6))
    pot = _box(9.5, 4.5, 10, (-12, -6.5, 1.6 + 5))
    return pcb.union(ind).union(c1).union(c2).union(pot)


def lm393_encoder():
    pcb = _box(32, 14, 1.6, (0, 0, 0.8))
    pcb = pcb.cut(_cyl_z(3.0, 5, (-11, 0, -1)))
    slot = _box(12, 6.5, 11, (9, 0, 1.6 + 5.5)).cut(_box(5, 7, 8, (9, 0, 1.6 + 7.5)))
    return pcb.union(slot)


def battery_2x18650():
    holder = _box(77, 41, 21, (0, 0, 10.5)).cut(_box(73, 38, 20, (0, 0, 11.5)))
    for y in (-9.4, 9.4):
        holder = holder.union(cq.Workplane("YZ").circle(9.3).extrude(65).translate((-32.5, y, 11)))
    return holder


def capacitor_1000uf():
    return _cyl_z(10, 17, (0, 0, 0))     # 1000 uF / 16 V radial, size typical - MEASURE


def screw_terminal_2p():
    return _box(10.2, 7.6, 10, (0, 0, 5))  # 5.08 mm pitch, typical - MEASURE
