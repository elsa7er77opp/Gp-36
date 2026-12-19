"""One-page PDF reports with QPdfWriter (no extra packages). Every page carries the data mark (SIMULATED / REPLAY /
live) in its header and footer."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QMarginsF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPageLayout, QPageSize, QPainter, QPdfWriter, QPen

from .. import APP_NAME, __version__
from .plotdraw import PRINT_COLORS, SERIES_LIGHT, draw_plot

INK, INK2, RULE = QColor("#17191B"), QColor("#50565C"), QColor("#C9C6BF")


class Page:
    def __init__(self, path: Path, title: str, mark: str):
        self.w = QPdfWriter(str(path))
        self.w.setPageLayout(QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Portrait, QMarginsF(14, 14, 14, 14),
                                         QPageLayout.Millimeter))
        self.w.setResolution(150)
        self.w.setTitle(title)
        self.w.setCreator(f"{APP_NAME} {__version__}")
        self.p = QPainter(self.w)
        r = self.w.pageLayout().paintRectPixels(150)
        self.W, self.H = r.width(), r.height()
        self.y = 0.0
        self.mark = mark
        self._header(title)

    def font(self, size, family="Bahnschrift", bold=False):
        f = QFont(family)
        f.setPointSizeF(size)
        f.setBold(bold)
        self.p.setFont(f)

    def _header(self, title):
        self.font(16, bold=True)
        self.p.setPen(INK)
        self.p.drawText(QRectF(0, 0, self.W * 0.7, 40), Qt.AlignLeft | Qt.AlignVCenter, title)
        self.font(8, "Segoe UI")
        self.p.setPen(INK2)
        self.p.drawText(QRectF(0, 0, self.W, 40), Qt.AlignRight | Qt.AlignVCenter,
                        f"{APP_NAME} {__version__}\n{datetime.now():%Y-%m-%d %H:%M}")
        self.y = 46
        self.banner(self.mark)

    def banner(self, mark):
        h = 26
        if mark:
            self.p.fillRect(QRectF(0, self.y, self.W, h), INK)
            pen = QPen(QColor(255, 255, 255, 60), 2)
            self.p.setPen(pen)
            x = 0.0
            while x < self.W:
                self.p.drawLine(int(x), int(self.y + h), int(x + 14), int(self.y))
                x += 9
            self.font(10, bold=True)
            self.p.setPen(QColor("#FFFFFF"))
            self.p.drawText(QRectF(10, self.y, self.W - 20, h), Qt.AlignVCenter | Qt.AlignLeft, mark)
        else:
            self.p.setPen(QPen(RULE, 1))
            self.p.drawLine(0, int(self.y + h / 2), int(self.W), int(self.y + h / 2))
        self.y += h + 12

    def text(self, s, size=9.5, bold=False, color=INK, family="Segoe UI", gap=6):
        self.font(size, family, bold)
        self.p.setPen(color)
        rect = QRectF(0, self.y, self.W, self.H - self.y)
        br = self.p.boundingRect(rect, Qt.TextWordWrap, s)
        self.p.drawText(rect, Qt.TextWordWrap, s)
        self.y += br.height() + gap

    def table(self, header, rows, widths=None, size=8.5):
        n = len(header)
        widths = widths or [1.0 / n] * n
        xs = [0.0]
        for w in widths:
            xs.append(xs[-1] + w * self.W)
        rh = size * 3.1
        self.font(size, "Bahnschrift", True)
        self.p.setPen(INK2)
        for i, h in enumerate(header):
            self.p.drawText(QRectF(xs[i] + 3, self.y, xs[i + 1] - xs[i] - 6, rh), Qt.AlignVCenter | Qt.AlignLeft, str(h))
        self.y += rh
        self.p.setPen(QPen(RULE, 1))
        self.p.drawLine(0, int(self.y), int(self.W), int(self.y))
        self.font(size, "Cascadia Mono")
        for r in rows:
            if self.y + rh > self.H - 40:
                break
            self.p.setPen(INK)
            for i, v in enumerate(r):
                self.p.drawText(QRectF(xs[i] + 3, self.y, xs[i + 1] - xs[i] - 6, rh), Qt.AlignVCenter | Qt.AlignLeft,
                                str(v))
            self.y += rh
            self.p.setPen(QPen(RULE, 0.5))
            self.p.drawLine(0, int(self.y), int(self.W), int(self.y))
        self.y += 10

    def plot(self, series, t0, t1, title, unit="", h=280):
        ser = [(n, SERIES_LIGHT[i % len(SERIES_LIGHT)], pts) for i, (n, pts) in enumerate(series)]
        draw_plot(self.p, QRectF(0, self.y, self.W, h), ser, t0, t1, PRINT_COLORS, title, unit, px=1.6)
        self.y += h + 10

    def finish(self, footer=""):
        self.font(7.5, "Segoe UI")
        self.p.setPen(INK2)
        mark = self.mark or "Live sources"
        self.p.drawText(QRectF(0, self.H - 30, self.W, 30), Qt.AlignLeft | Qt.AlignVCenter | Qt.TextWordWrap,
                        f"{mark}. {footer}")
        self.p.end()
