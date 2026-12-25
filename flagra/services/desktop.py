import ctypes
import os
from ctypes import wintypes

from PySide6.QtCore import QRect

EXTENDED_FRAME_BOUNDS, CLOAKED = 9, 14
TOOL_WINDOW = 0x80


def windows():
    user32 = ctypes.WinDLL("user32")
    dwm = ctypes.WinDLL("dwmapi")
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(handle, _):
        handle = wintypes.HWND(handle)
        if not user32.IsWindowVisible(handle) or user32.IsIconic(handle):
            return True
        if user32.GetWindowLongW(handle, -20) & TOOL_WINDOW:
            return True
        hidden = wintypes.DWORD()
        dwm.DwmGetWindowAttribute(handle, CLOAKED, ctypes.byref(hidden), ctypes.sizeof(hidden))
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(handle, ctypes.byref(owner))
        if hidden.value or owner.value == os.getpid():
            return True
        rect = wintypes.RECT()
        if dwm.DwmGetWindowAttribute(handle, EXTENDED_FRAME_BOUNDS, ctypes.byref(rect), ctypes.sizeof(rect)):
            if not user32.GetWindowRect(handle, ctypes.byref(rect)):
                return True
        width, height = rect.right - rect.left, rect.bottom - rect.top
        if width > 60 and height > 40:
            found.append(QRect(rect.left, rect.top, width, height))
        return True

    user32.EnumWindows(visit, 0)
    return found


def on_screen(rects, screen):
    ratio, area = screen.devicePixelRatio(), screen.geometry()
    local = []
    for rect in rects:
        box = QRect(round((rect.x() - area.x()) / ratio), round((rect.y() - area.y()) / ratio),
                    round(rect.width() / ratio), round(rect.height() / ratio))
        box &= QRect(0, 0, area.width(), area.height())
        if box.width() > 20 and box.height() > 20:
            local.append(box)
    return local
