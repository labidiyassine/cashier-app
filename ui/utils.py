from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor, QFont
from PyQt6.QtCore import Qt, QSize

from core.images import resolve_image_path

_placeholder_cache = {}


def _build_placeholder(size):
    """A simple gray square with a '?' — used when a product has no image."""
    if size in _placeholder_cache:
        return _placeholder_cache[size]

    pixmap = QPixmap(size, size)
    pixmap.fill(QColor("#3a3a5c"))
    painter = QPainter(pixmap)
    painter.setPen(QColor("#aaaaaa"))
    font = QFont("Arial", int(size * 0.4), QFont.Weight.Bold)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "?")
    painter.end()

    _placeholder_cache[size] = pixmap
    return pixmap


def product_pixmap(image_path, size=48):
    """Return a QPixmap for a product's image_path, or a placeholder if missing."""
    full_path = resolve_image_path(image_path)
    if full_path:
        pixmap = QPixmap(full_path)
        if not pixmap.isNull():
            return pixmap.scaled(
                size, size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
    return _build_placeholder(size)


def product_icon(image_path, size=48):
    """Return a QIcon for a product's image_path, or a placeholder if missing."""
    return QIcon(product_pixmap(image_path, size))


def icon_size(size=48):
    return QSize(size, size)
