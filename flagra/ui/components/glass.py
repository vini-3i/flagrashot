import ctypes
from ctypes import wintypes

from PySide6.QtCore import QPoint, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap

from flagra.ui import theme


def _dots():
    tile = QPixmap(28, 28)
    tile.fill(Qt.transparent)
    painter = QPainter(tile)
    painter.fillRect(13, 13, 2, 2, QColor(255, 255, 255, 22))
    painter.end()
    return tile


def _color(value, alpha):
    color = QColor(value)
    color.setAlpha(alpha)
    return color


def _shapes(size):
    canvas = QPixmap(size)
    canvas.fill(QColor(theme.BACKGROUND))
    painter = QPainter(canvas)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    width, height = size.width(), size.height()
    for color, x, y, radius in ((_color(theme.YELLOW, 80), 0.86, 0.20, 0.20),
                                (_color(theme.RED, 75), 0.06, 0.82, 0.19),
                                (_color(theme.YELLOW, 40), 0.46, 0.60, 0.13)):
        painter.setBrush(color)
        painter.drawEllipse(QRectF(x * width - radius * width, y * height - radius * width,
                                   2 * radius * width, 2 * radius * width))
    painter.end()
    return canvas


def _blur(pixmap):
    size = pixmap.size()
    small = pixmap
    for divisor in (4, 12, 36):
        small = small.scaled(max(1, size.width() // divisor), max(1, size.height() // divisor),
                             Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    for divisor in (24, 17, 12, 8, 6, 4, 3, 2, 1):
        small = small.scaled(max(1, size.width() // divisor), max(1, size.height() // divisor),
                             Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    return small


def backdrop(size):
    size = QSize(max(1, size.width()), max(1, size.height()))
    frost = _blur(_shapes(size))
    ground = QPixmap(size)
    ground.fill(QColor(theme.BACKGROUND))
    painter = QPainter(ground)
    painter.setOpacity(0.55)
    painter.drawPixmap(0, 0, frost)
    painter.setOpacity(1)
    painter.drawTiledPixmap(ground.rect(), _dots())
    painter.end()
    return ground, frost


def paint(widget, painter, radius, border=None):
    box = QRectF(widget.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
    path = QPainterPath()
    path.addRoundedRect(box, radius, radius)
    painter.setRenderHint(QPainter.Antialiasing)
    window = widget.window()
    frost = getattr(window, "frost", None)
    painter.save()
    painter.setClipPath(path)
    if frost is not None:
        painter.drawPixmap(-widget.mapTo(window, QPoint(0, 0)), frost)
    else:
        painter.fillRect(widget.rect(), QColor(theme.SURFACE))
    painter.fillRect(widget.rect(), QColor(255, 255, 255, 11))
    painter.fillRect(QRectF(0, 0, widget.width(), 1.5), QColor(255, 255, 255, 40))
    painter.restore()
    painter.setPen(QPen(border or QColor(255, 255, 255, 28), 1))
    painter.setBrush(Qt.NoBrush)
    painter.drawPath(path)


def dark_title_bar(widget):
    try:
        dwm = ctypes.WinDLL("dwmapi")
        handle = wintypes.HWND(int(widget.winId()))
        for attribute, value in ((20, 1), (34, 0x002C2C2C), (35, 0x00111111), (36, 0x00F5F5F5)):
            data = wintypes.DWORD(value)
            dwm.DwmSetWindowAttribute(handle, attribute, ctypes.byref(data), ctypes.sizeof(data))
    except (OSError, AttributeError):
        pass
