"""One plot renderer for the screen (PlotItem), PNG files and PDF reports, so all three look the same."""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF


def nice_step(span: float, n: int = 4) -> float:
    if span <= 0 or not math.isfinite(span):
        return 1.0
    raw = span / n
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * mag:
            return m * mag
    return 10 * mag


def decimate(points: list, t0: float, t1: float, max_n: int) -> list:
    """Keep min and max per pixel bucket, so spikes survive. Missing values (None) break the line."""
    pts = [p for p in points if t0 <= p[0] <= t1]
    if len(pts) <= max_n * 2:
        return pts
    out, bucket, b_i = [], [], None
    span = (t1 - t0) or 1.0
    for p in pts:
        i = int((p[0] - t0) / span * max_n)
        if i != b_i and bucket:
            vals = [q for q in bucket if q[1] is not None]
            if len(vals) < len(bucket):
                out.append((bucket[0][0], None))
            if vals:
                lo = min(vals, key=lambda q: q[1])
                hi = max(vals, key=lambda q: q[1])
                out.extend(sorted({lo, hi}, key=lambda q: q[0]))
            bucket = []
        b_i = i
        bucket.append(p)
    vals = [q for q in bucket if q[1] is not None]
    out.extend(vals[:1] + vals[-1:])
    return out


def _grid_pen(color, px, fast):
    pen = QPen(color, 1 if fast else 1 * px, Qt.DotLine)
    pen.setCosmetic(fast)
    return pen


def draw_plot(p: QPainter, rect: QRectF, series: list, t0: float, t1: float, colors: dict, title: str = "",
              unit: str = "", cursor_t: float | None = None, sel: tuple | None = None, font_family: str = "Cascadia Mono",
              label_family: str = "Bahnschrift", px: float = 1.0, y_range: tuple | None = None,
              t_origin: float | None = None, fast: bool = False) -> dict:
    """series = [(name, color, [(t, v|None), ...])]. Returns the y range used and the values at the cursor."""
    p.save()
    p.setRenderHint(QPainter.Antialiasing, True)
    text, text2, line = QColor(colors["text"]), QColor(colors["text2"]), QColor(colors["line"])
    left, top, right, bottom = 56 * px, 22 * px, 8 * px, 20 * px
    plot = QRectF(rect.left() + left, rect.top() + top, max(10.0, rect.width() - left - right),
                  max(10.0, rect.height() - top - bottom))
    lf = QFont(label_family)
    lf.setPixelSize(int(12 * px))
    nf = QFont(font_family)
    nf.setPixelSize(int(11 * px))
    p.setFont(lf)
    p.setPen(text2)
    p.drawText(QRectF(rect.left() + 4 * px, rect.top(), rect.width() * 0.6, top), Qt.AlignVCenter | Qt.AlignLeft,
               f"{title}" + (f"  [{unit}]" if unit else ""))

    vis = [(n, c, decimate(pts, t0, t1, int(plot.width()))) for n, c, pts in series]
    vals = [v for _, _, pts in vis for _, v in pts if v is not None and math.isfinite(v)]
    if y_range:
        lo, hi = y_range
    elif vals:
        lo, hi = min(vals), max(vals)
        if hi - lo < 1e-9:
            lo, hi = lo - 1, hi + 1
        pad = (hi - lo) * 0.08
        lo, hi = lo - pad, hi + pad
    else:
        lo, hi = 0.0, 1.0

    # grid
    p.setPen(QPen(line, 1 * px))
    p.drawRect(plot)
    step = nice_step(hi - lo)
    p.setFont(nf)
    k0 = math.ceil(lo / step)
    for k in range(k0, k0 + 40):                     # bounded: never loops forever on odd ranges
        y = k * step
        if y > hi + 1e-12:
            break
        yy = plot.bottom() - (y - lo) / (hi - lo) * plot.height()
        p.setPen(_grid_pen(line, px, fast))
        p.drawLine(QPointF(plot.left(), yy), QPointF(plot.right(), yy))
        p.setPen(text2)
        p.drawText(QRectF(rect.left(), yy - 8 * px, left - 6 * px, 16 * px), Qt.AlignVCenter | Qt.AlignRight,
                   f"{y:.4g}")
    # time labels relative to t_origin (live: origin = now, labels -30 s .. now; replay: origin = session start)
    org = 0.0 if t_origin is None else t_origin
    tstep = nice_step(t1 - t0, 6)
    k = math.ceil((t0 - org) / tstep - 1e-9)
    for _ in range(60):                              # bounded as above
        if org + k * tstep > t1 + 1e-9:
            break
        tt = org + k * tstep
        rel = k * tstep
        xx = plot.left() + (tt - t0) / (t1 - t0) * plot.width()
        p.setPen(_grid_pen(line, px, fast))
        p.drawLine(QPointF(xx, plot.top()), QPointF(xx, plot.bottom()))
        p.setPen(text2)
        lab = "now" if (t_origin is not None and t_origin >= t1 - 1e-6 and abs(rel) < 1e-9) else \
            (f"{rel:.1f} s" if tstep < 1 else f"{rel:.0f} s")
        fm = p.fontMetrics()
        lw = fm.horizontalAdvance(lab)
        cx = min(max(xx, plot.left() + lw / 2), plot.right() - lw / 2)     # keep the end labels inside
        p.drawText(QRectF(cx - 40 * px, plot.bottom() + 2 * px, 80 * px, bottom - 2 * px), Qt.AlignCenter, lab)
        k += 1

    if sel:
        a, b = sorted(sel)
        xa = plot.left() + (max(a, t0) - t0) / (t1 - t0) * plot.width()
        xb = plot.left() + (min(b, t1) - t0) / (t1 - t0) * plot.width()
        c = QColor(colors["accent"])
        c.setAlpha(40)
        p.fillRect(QRectF(xa, plot.top(), max(1.0, xb - xa), plot.height()), c)

    p.setClipRect(plot)
    for name, color, pts in vis:
        if fast:
            # screen: a 1-device-pixel cosmetic line drawn twice (offset) - looks ~1.6 px, ~20x cheaper than a
            # 1.6 px antialiased stroke (measured: 0.03 vs 1.4 ms per 200-point line, build/bench_lines.py)
            pen = QPen(QColor(color), 1)
            pen.setCosmetic(True)
        else:
            pen = QPen(QColor(color), 1.6 * px)
            pen.setCapStyle(Qt.FlatCap)
        p.setPen(pen)

        def poly(r):
            p.drawPolyline(r)
            if fast:
                p.translate(0, 0.7)
                p.drawPolyline(r)
                p.translate(0, -0.7)
        run = []
        pl, pb = plot.left(), plot.bottom()
        kx, ky = plot.width() / (t1 - t0), plot.height() / (hi - lo)
        isf = math.isfinite
        for t, v in pts:
            if v is None or not isf(v):
                if len(run) > 1:
                    poly(QPolygonF(run))
                run = []
                continue
            run.append(QPointF(pl + (t - t0) * kx, pb - (v - lo) * ky))
        if len(run) > 1:
            poly(QPolygonF(run))
        elif len(run) == 1:
            p.drawEllipse(run[0], 1.5 * px, 1.5 * px)
    p.setClipping(False)

    # legend (top right)
    p.setFont(lf)
    x = plot.right()
    for name, color, _ in reversed(vis):
        w = p.fontMetrics().horizontalAdvance(name) + 18 * px
        x -= w
        p.fillRect(QRectF(x, rect.top() + top / 2 - 1 * px, 10 * px, 2.5 * px), QColor(color))
        p.setPen(text2)
        p.drawText(QRectF(x + 13 * px, rect.top(), w, top), Qt.AlignVCenter | Qt.AlignLeft, name)

    at_cursor = {}
    if cursor_t is not None and t0 <= cursor_t <= t1:
        xx = plot.left() + (cursor_t - t0) / (t1 - t0) * plot.width()
        p.setPen(QPen(QColor(colors["accent"]), 1 * px))
        p.drawLine(QPointF(xx, plot.top()), QPointF(xx, plot.bottom()))
        for name, _c, pts in series:
            best = None
            for t, v in pts:
                if t <= cursor_t:
                    best = (t, v)
                else:
                    break
            at_cursor[name] = best
    p.restore()
    return {"lo": lo, "hi": hi, "at_cursor": at_cursor}


def plot_to_png(path: str, series: list, t0: float, t1: float, colors: dict, title: str, unit: str = "",
                w: int = 1200, h: int = 420, mark: str = "") -> None:
    from PySide6.QtGui import QImage
    img = QImage(w, h, QImage.Format_ARGB32)
    img.fill(QColor(colors["surface"]))
    p = QPainter(img)
    draw_plot(p, QRectF(0, 0, w, h - (24 if mark else 0)), series, t0, t1, colors, title, unit, px=1.4)
    if mark:
        f = QFont("Bahnschrift")
        f.setPixelSize(16)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(colors["text"]))
        p.drawText(QRectF(8, h - 24, w - 16, 22), Qt.AlignLeft | Qt.AlignVCenter, mark)
    p.end()
    img.save(path)


PRINT_COLORS = {"text": "#17191B", "text2": "#50565C", "line": "#C9C6BF", "accent": "#1F5FBF", "surface": "#FFFFFF"}
SERIES_DARK = ["#E7E9EB", "#B99CFF", "#7CC4D8"]      # no state colours, not the accent
SERIES_LIGHT = ["#17191B", "#6B3FC4", "#1F7C93"]
