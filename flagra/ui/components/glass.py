import ctypes
from ctypes import wintypes

from PySide6.QtCore import QEvent, QObject, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QDialog, QMenu

from flagra.ui import theme

DARK, CORNERS, BORDER, CAPTION, TEXT = 20, 33, 34, 35, 36
ROUND, ROUND_SMALL = 2, 3


def paint(widget, painter, radius, border=None, fill=theme.SURFACE):
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor(border or theme.BORDER), 1))
    painter.setBrush(QColor(fill))
    painter.drawRoundedRect(QRectF(widget.rect()).adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)


def frosted(pixmap):
    size = pixmap.size()
    small = pixmap
    for divisor in (2, 4, 8):
        small = small.scaled(max(1, size.width() // divisor), max(1, size.height() // divisor),
                             Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    for divisor in (6, 4, 2, 1):
        small = small.scaled(max(1, size.width() // divisor), max(1, size.height() // divisor),
                             Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    small.setDevicePixelRatio(pixmap.devicePixelRatio())
    return small


def _set(widget, values):
    try:
        dwm = ctypes.WinDLL("dwmapi")
        handle = wintypes.HWND(int(widget.winId()))
        for attribute, value in values:
            data = wintypes.DWORD(value)
            dwm.DwmSetWindowAttribute(handle, attribute, ctypes.byref(data), ctypes.sizeof(data))
    except (OSError, AttributeError):
        pass


def dark_title_bar(widget):
    _set(widget, ((DARK, 1), (BORDER, 0x002A2A2A), (CAPTION, 0x000D0D0D), (TEXT, 0x00F5F5F5)))


def round_corners(widget):
    _set(widget, ((CORNERS, ROUND_SMALL if isinstance(widget, QMenu) else ROUND), (BORDER, 0x003A3A3A)))


class Chrome(QObject):
    def eventFilter(self, watched, event):
        if event.type() == QEvent.Show:
            if isinstance(watched, QDialog) and watched.isWindow():
                dark_title_bar(watched)
            elif isinstance(watched, QMenu):
                round_corners(watched)
        return False
