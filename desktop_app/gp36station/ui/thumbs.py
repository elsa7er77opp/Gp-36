"""Session thumbnails for the library: the middle frame of the recording, decoded on demand."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize
from PySide6.QtGui import QColor, QImage
from PySide6.QtQuick import QQuickImageProvider

from ..core import recorder as rec


class ThumbProvider(QQuickImageProvider):
    def __init__(self, sessions_dir: Path):
        super().__init__(QQuickImageProvider.Image)
        self.dir = Path(sessions_dir)

    def requestImage(self, id_, size, requested):
        d = self.dir / id_.split("?")[0]
        img = QImage()
        rows = rec.read_frames_index(d) if d.is_dir() else []
        if rows:
            img.loadFromData(rec.read_jpeg(d, rows[len(rows) // 2]), "JPG")
        if img.isNull():
            img = QImage(160, 120, QImage.Format_RGB32)
            img.fill(QColor("#1C2024"))
        w = requested.width() if requested.width() > 0 else 160
        img = img.scaledToWidth(w)
        if size is not None:
            size.setWidth(img.width())
            size.setHeight(img.height())
        return img
