"""Draws the GP36 Station icon (no logo of anyone: an instrument bezel with a road line) into gp36station/ui/icon.ico
and icon.png. Run: .venv/Scripts/python.exe build_tools/make_icon.py"""
import math
import sys
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPainterPath, QPen, QPolygonF

app = QGuiApplication(sys.argv[:1])
OUT = Path(__file__).resolve().parents[1] / "gp36station" / "ui"


def draw(n: int) -> QImage:
    img = QImage(n, n, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    s = n / 64.0
    # dark rounded plate
    path = QPainterPath()
    path.addRoundedRect(QRectF(2 * s, 2 * s, 60 * s, 60 * s), 12 * s, 12 * s)
    p.fillPath(path, QColor("#15181B"))
    # octagon bezel (the STOP frame shape)
    r, c = 23 * s, 32 * s
    pts = [QPointF(c + r * math.cos(math.radians(22.5 + 45 * k)), c + r * math.sin(math.radians(22.5 + 45 * k)))
           for k in range(8)]
    p.setPen(QPen(QColor("#E7E9EB"), max(1.5, 4 * s)))
    p.setBrush(Qt.NoBrush)
    p.drawPolygon(QPolygonF(pts))
    # road: two converging lines and a centre dash, accent blue
    p.setPen(QPen(QColor("#7FB2FF"), max(1.2, 3 * s), Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(22 * s, 46 * s), QPointF(29 * s, 20 * s))
    p.drawLine(QPointF(42 * s, 46 * s), QPointF(35 * s, 20 * s))
    if n >= 32:
        p.setPen(QPen(QColor("#E7E9EB"), max(1.0, 2.2 * s), Qt.SolidLine, Qt.FlatCap))
        p.drawLine(QPointF(32 * s, 44 * s), QPointF(32 * s, 38 * s))
        p.drawLine(QPointF(32 * s, 33 * s), QPointF(32 * s, 29 * s))
    p.end()
    return img


big = draw(256)
big.save(str(OUT / "icon.png"))
# Qt writes a multi-size .ico only one image at a time; write 256 px (Windows scales it) via QImageWriter
ok = big.save(str(OUT / "icon.ico"), "ICO")
print("icon.png", (OUT / "icon.png").stat().st_size, "icon.ico", ok, (OUT / "icon.ico").stat().st_size if ok else 0)
