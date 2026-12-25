import ctypes
from ctypes import wintypes

from PySide6.QtCore import QAbstractNativeEventFilter, QTimer

WM_HOTKEY = 0x0312
MOD_NOREPEAT = 0x4000


class GlobalHotkey(QAbstractNativeEventFilter):
    def __init__(self, qt, callback, identifier=1):
        super().__init__()
        self.ID = identifier
        self.callback = callback
        self.active = False
        qt.installNativeEventFilter(self)
        qt.aboutToQuit.connect(self.unregister)

    def register(self, modifiers, key):
        self.unregister()
        self.active = bool(ctypes.windll.user32.RegisterHotKey(
            None, self.ID, MOD_NOREPEAT | modifiers, key))
        return self.active

    def unregister(self):
        if self.active:
            ctypes.windll.user32.UnregisterHotKey(None, self.ID)
            self.active = False

    def nativeEventFilter(self, event_type, message):
        if event_type == b"windows_generic_MSG":
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == WM_HOTKEY and msg.wParam == self.ID:
                QTimer.singleShot(0, self.callback)
                return True, 0
        return False, 0
