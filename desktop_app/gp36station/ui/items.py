"""Custom Qt Quick items drawn with QPainter: the picture with boxes (VideoItem) and the plots (PlotItem)."""
from __future__ import annotations

import time
from collections import deque

from PySide6.QtCore import Property, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen
from PySide6.QtQml import QmlElement
from PySide6.QtQuick import QQuickPaintedItem

from .plotdraw import draw_plot

QML_IMPORT_NAME = "GP36"
QML_IMPORT_MAJOR_VERSION = 1

FEEDS: dict[str, list] = {}           # feed name -> VideoItems showing it


def feed_items(name: str) -> list:
    """VideoItems of a feed that still exist (a closed detached window deletes its item without telling us)."""
    import shiboken6
    lst = FEEDS.get(name, [])
    alive = [it for it in lst if not hasattr(it, "metaObject") or shiboken6.isValid(it)]
    if len(alive) != len(lst):
        FEEDS[name] = alive
    return list(alive)
PAINT_LAT_MS = deque(maxlen=600)      # receive -> painted, live feed only
PLOT_SOURCES: dict = {}               # name -> callable(channel, t0, t1) -> [(t, v)]


def bgr_qimage(bgr) -> QImage:
    h, w = bgr.shape[:2]
    return QImage(bgr.data, w, h, 3 * w, QImage.Format_BGR888)


@QmlElement
class VideoItem(QQuickPaintedItem):
    feedChanged = Signal()
    colorsChanged = Signal()
    infoChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._feed = ""
        self._colors = {"bg": "#0E1012", "text": "#E7E9EB", "text2": "#A3ACB4", "hazard": "#B99CFF",
                        "coco": "#E7E9EB", "line": "#2A3036"}
        self.frame = None          # object with .bgr, .t_rx, .seq, .w, .h
        self.result = None         # dict with dets, wh, seq
        self.corridor = (0.25, 0.75)
        self.now_fn = None          # session clock for ages
        self.mark = ""              # "SIMULATED" / "REPLAY"
        self.empty_text = "No picture."
        self.stale_s = 1.0
        self._info = ""
        self.setAntialiasing(True)
        self.setRenderTarget(QQuickPaintedItem.FramebufferObject)

    def _get_feed(self):
        return self._feed

    def _set_feed(self, v):
        if v == self._feed:
            return
        if self._feed and self in FEEDS.get(self._feed, []):
            FEEDS[self._feed].remove(self)
        self._feed = v
        FEEDS.setdefault(v, []).append(self)
        self.feedChanged.emit()

    feed = Property(str, _get_feed, _set_feed, notify=feedChanged)

    def _get_colors(self):
        return self._colors

    def _set_colors(self, v):
        self._colors.update({k: (c.name() if isinstance(c, QColor) else str(c)) for k, c in dict(v).items()})
        self.colorsChanged.emit()
        self.update()

    colors = Property("QVariantMap", _get_colors, _set_colors, notify=colorsChanged)

    hintChanged = Signal()

    def _get_hint(self):
        return getattr(self, "_hint", "")

    def _set_hint(self, v):
        self._hint = v
        self.hintChanged.emit()
        self.update()

    hint = Property(str, _get_hint, _set_hint, notify=hintChanged)    # empty-state text for this page (optional)

    def _get_info(self):
        return self._info

    info = Property(str, _get_info, notify=infoChanged)

    def push(self, frame=None, result=None, mark=None, empty_text=None, corridor=None, now_fn=None):
        if frame is not None:
            self.frame = frame
        if result is not None:
            self.result = result
        if mark is not None:
            self.mark = mark
        if empty_text is not None:
            self.empty_text = empty_text
        if corridor is not None:
            self.corridor = corridor
        if now_fn is not None:
            self.now_fn = now_fn
        self.update()

    def clear(self):
        self.frame, self.result = None, None
        self.update()

    def paint(self, p: QPainter):
        W, H = self.width(), self.height()
        c = self._colors
        p.fillRect(QRectF(0, 0, W, H), QColor(c["bg"]))
        fr = self.frame
        lf = QFont("Bahnschrift")
        if fr is None or fr.bgr is None:
            lf.setPixelSize(18)
            p.setFont(lf)
            p.setPen(QColor(c["text2"]))
            p.drawText(QRectF(24, 0, W - 48, H), Qt.AlignCenter | Qt.TextWordWrap, getattr(self, "_hint", "") or self.empty_text)
            return
        img = bgr_qimage(fr.bgr)
        iw, ih = img.width(), img.height()
        s = min(W / iw, H / ih)
        dw, dh = iw * s, ih * s
        ox, oy = (W - dw) / 2, (H - dh) / 2
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        p.drawImage(QRectF(ox, oy, dw, dh), img)
        age = None
        if self.now_fn is not None:
            age = self.now_fn() - fr.t_rx
            # receive -> first paint of THIS frame (later repaints of the same frame, e.g. for a new box, are not counted)
            if self._feed == "live" and getattr(fr, "seq", None) != getattr(self, "_lat_seq", None):
                self._lat_seq = getattr(fr, "seq", None)
                PAINT_LAT_MS.append(age * 1000.0)
        stale = age is not None and self._feed == "live" and age > self.stale_s
        if stale:
            p.fillRect(QRectF(ox, oy, dw, dh), QColor(0, 0, 0, 150))

        # corridor
        pen = QPen(QColor(c["text"]), 1.2)
        pen.setDashPattern([6, 6])
        p.setPen(pen)
        for x in self.corridor:
            xx = ox + x * dw
            p.drawLine(QPointF(xx, oy + 0.4 * dh), QPointF(xx, oy + dh))

        # boxes
        r = self.result
        nf = QFont("Cascadia Mono")
        nf.setPixelSize(max(11, int(12 * min(1.6, s))))
        p.setFont(nf)
        fm = p.fontMetrics()
        if r is not None:
            rw, rh = r.get("wh", [iw, ih])
            sx, sy = dw / rw, dh / rh
            placed = []
            for d in r.get("dets", []):
                ns, _cid, name, conf, x1, y1, x2, y2, tid = d
                col = QColor(c["hazard"] if ns == "hazard" else c["coco"])
                rect = QRectF(ox + x1 * sx, oy + y1 * sy, (x2 - x1) * sx, (y2 - y1) * sy)
                p.setPen(QPen(QColor(0, 0, 0, 160), 4))
                p.drawRect(rect)
                p.setPen(QPen(col, 2))
                p.drawRect(rect)
                label = f"{'#' + str(tid) + ' ' if tid is not None else ''}{name.replace('_', ' ')} {conf:.2f}"
                tw, th = fm.horizontalAdvance(label) + 8, fm.height() + 2
                tag = QRectF(min(rect.left(), ox + dw - tw), max(oy, rect.top() - th), tw, th)   # stays inside the picture
                for _ in range(12):                      # labels of close boxes must not cover each other
                    hit = next((o for o in placed if o.intersects(tag)), None)
                    if hit is None:
                        break
                    tag.moveTop(hit.bottom() + 1)
                placed.append(QRectF(tag))
                p.fillRect(tag, col)
                p.setPen(QColor("#0E1012"))
                p.drawText(tag.adjusted(4, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft, label)

        # marks
        if self.mark:
            lf.setPixelSize(13)
            lf.setBold(True)
            p.setFont(lf)
            tw = p.fontMetrics().horizontalAdvance(self.mark) + 20
            tag = QRectF(ox + 8, oy + dh - 32, tw, 24)       # bottom-left: the camera's own text sits at the top
            p.fillRect(tag, QColor(0, 0, 0, 190))
            hp = QPen(QColor(255, 255, 255, 70), 1)
            p.setPen(hp)
            x = tag.left()
            while x < tag.right():                       # hatch = SIMULATED / REPLAY pattern
                p.drawLine(QPointF(x, tag.bottom()), QPointF(min(x + 10, tag.right()), tag.top()))
                x += 6
            p.setPen(QColor("#FFFFFF"))
            p.drawText(tag, Qt.AlignCenter, self.mark)
        if stale:
            lf.setPixelSize(20)
            lf.setBold(False)
            p.setFont(lf)
            p.setPen(QColor("#FFFFFF"))
            p.drawText(QRectF(ox, oy, dw, dh), Qt.AlignCenter, f"Picture is {age:.1f} s old")


@QmlElement
class PlotItem(QQuickPaintedItem):
    changed = Signal()
    cursorChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._source = "live"
        self._channels = []
        self._names = []
        self._title = ""
        self._unit = ""
        self._window = 30.0
        self._t_end = -1.0
        self._paused = False
        self._colors = {"text": "#E7E9EB", "text2": "#A3ACB4", "line": "#2A3036", "accent": "#7FB2FF",
                        "surface": "#15181B"}
        self._series_colors = ["#E7E9EB", "#B99CFF", "#7CC4D8"]
        self._cursor = -1.0
        self._sel_a = -1.0
        self._sel_b = -1.0
        self._readout = ""
        self._tick = 0
        self.setAntialiasing(True)
        self.setRenderTarget(QQuickPaintedItem.FramebufferObject)
        self.setAcceptedMouseButtons(Qt.LeftButton)
        self.setAcceptHoverEvents(True)
        self._drag = None

    def _p(name, typ, default_attr, sig="changed"):
        def g(self):
            return getattr(self, default_attr)

        def s(self, v):
            setattr(self, default_attr, v)
            getattr(self, sig).emit()
            self.update()
        return g, s

    source = Property(str, *_p("source", str, "_source"), notify=changed)
    channels = Property("QStringList", *_p("channels", list, "_channels"), notify=changed)
    names = Property("QStringList", *_p("names", list, "_names"), notify=changed)
    title = Property(str, *_p("title", str, "_title"), notify=changed)
    unit = Property(str, *_p("unit", str, "_unit"), notify=changed)
    windowS = Property(float, *_p("windowS", float, "_window"), notify=changed)
    tEnd = Property(float, *_p("tEnd", float, "_t_end"), notify=changed)
    paused = Property(bool, *_p("paused", bool, "_paused"), notify=changed)
    cursorT = Property(float, *_p("cursorT", float, "_cursor", "cursorChanged"), notify=cursorChanged)
    tick = Property(int, *_p("tick", int, "_tick"), notify=changed)          # set by a QML timer -> repaint
    selA = Property(float, *_p("selA", float, "_sel_a", "cursorChanged"), notify=cursorChanged)
    selB = Property(float, *_p("selB", float, "_sel_b", "cursorChanged"), notify=cursorChanged)

    def _gc(self):
        return self._colors

    def _sc(self, v):
        self._colors.update({k: (c.name() if isinstance(c, QColor) else str(c)) for k, c in dict(v).items()})
        self.update()

    colors = Property("QVariantMap", _gc, _sc, notify=changed)

    def _gsc(self):
        return self._series_colors

    def _ssc(self, v):
        self._series_colors = [c.name() if isinstance(c, QColor) else str(c) for c in v]
        self.update()

    seriesColors = Property("QVariantList", _gsc, _ssc, notify=changed)

    def _gr(self):
        return self._readout

    readout = Property(str, _gr, notify=cursorChanged)

    def time_range(self):
        src = PLOT_SOURCES.get(self._source)
        if src is None:
            return 0.0, self._window
        t1 = self._t_end if self._t_end >= 0 else src.now()
        return t1 - self._window, t1

    def series(self, t0, t1):
        src = PLOT_SOURCES.get(self._source)
        out = []
        for i, ch in enumerate(self._channels):
            pts = src.history(ch, t0 - 1, t1 + 1) if src else []
            name = self._names[i] if i < len(self._names) else ch
            out.append((name, self._series_colors[i % len(self._series_colors)], pts))
        return out

    def paint(self, p: QPainter):
        t0, t1 = self.time_range()
        ser = self.series(t0, t1)
        sel = (self._sel_a, self._sel_b) if self._sel_a >= 0 and self._sel_b >= 0 else None
        src = PLOT_SOURCES.get(self._source)
        origin = getattr(src, "origin", None) if self._source == "replay" else t1
        res = draw_plot(p, QRectF(0, 0, self.width(), self.height()), ser, t0, t1, self._colors, self._title,
                        self._unit, cursor_t=self._cursor if self._cursor >= 0 else None, sel=sel, t_origin=origin, fast=True)
        if self._cursor >= 0:
            parts = []
            for name, v in res["at_cursor"].items():
                if v is None or v[1] is None:
                    parts.append(f"{name} -")
                else:
                    parts.append(f"{name} {v[1]:.2f}" if abs(v[1]) < 10 else f"{name} {v[1]:.1f}")
            txt = f"t {self._cursor:.2f} s  " + "  ".join(parts)
            if txt != self._readout:
                self._readout = txt
                self.cursorChanged.emit()

    def _t_at(self, x):
        t0, t1 = self.time_range()
        left, right = 56, 8
        w = max(1.0, self.width() - left - right)
        return t0 + (min(max(x - left, 0), w) / w) * (t1 - t0)

    def hoverMoveEvent(self, e):
        self._cursor = self._t_at(e.position().x())
        self.cursorChanged.emit()
        self.update()

    def hoverLeaveEvent(self, e):
        self._cursor = -1.0
        self._readout = ""
        self.cursorChanged.emit()
        self.update()

    def mousePressEvent(self, e):
        self._drag = self._t_at(e.position().x())
        self._sel_a = self._sel_b = self._drag
        self.cursorChanged.emit()

    def mouseMoveEvent(self, e):
        if self._drag is not None:
            self._sel_b = self._t_at(e.position().x())
            self._cursor = self._sel_b
            self.cursorChanged.emit()
            self.update()

    def mouseReleaseEvent(self, e):
        self._drag = None
        if abs(self._sel_b - self._sel_a) < 0.05:
            self._sel_a = self._sel_b = -1.0
        self.cursorChanged.emit()
        self.update()
