import ctypes
import os
import winsound
from ctypes import wintypes
from pathlib import Path

from flagra.core import resources, windows

SOUNDS = {"windows": "Padrão do Windows", "obturador": "Obturador", "toque": "Toque curto",
          "duplo": "Toque duplo", "arquivo": "Meu arquivo .wav", "nenhum": "Sem som"}
APP_ID = "Flagra.FlagraShot"


def register_identity(app_id, name, icon):
    key = rf"Software\Classes\AppUserModelId\{app_id}"
    try:
        windows.write_value(key, "DisplayName", name)
        windows.write_value(key, "IconUri", str(icon))
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except OSError:
        pass


class _Data(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND), ("uID", wintypes.UINT),
                ("uFlags", wintypes.UINT), ("uCallbackMessage", wintypes.UINT), ("hIcon", wintypes.HICON),
                ("szTip", wintypes.WCHAR * 128), ("dwState", wintypes.DWORD),
                ("dwStateMask", wintypes.DWORD), ("szInfo", wintypes.WCHAR * 256),
                ("uVersion", wintypes.UINT), ("szInfoTitle", wintypes.WCHAR * 64),
                ("dwInfoFlags", wintypes.DWORD), ("guidItem", ctypes.c_byte * 16),
                ("hBalloonIcon", wintypes.HICON)]


def _tray_window():
    user32 = ctypes.WinDLL("user32")
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(handle, _):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(wintypes.HWND(handle), ctypes.byref(owner))
        if owner.value == os.getpid():
            title = ctypes.create_unicode_buffer(128)
            user32.GetWindowTextW(wintypes.HWND(handle), title, 128)
            if "QTrayIconMessageWindow" in title.value:
                found.append(handle)
        return True

    user32.EnumWindows(visit, 0)
    return found[0] if found else None


def show_silent(title, text, warning=False):
    handle = _tray_window()
    if not handle:
        return False
    data = _Data(cbSize=ctypes.sizeof(_Data), hWnd=handle, uID=0, uFlags=0x10,
                 szInfo=text[:255], szInfoTitle=title[:63],
                 dwInfoFlags=(0x2 if warning else 0x4 | 0x20) | 0x10)  # NIIF_NOSOUND
    if not warning:
        data.hIcon = ctypes.windll.user32.LoadIconW(None, 32512)
        data.dwInfoFlags = 0x1 | 0x10
    return bool(ctypes.windll.shell32.Shell_NotifyIconW(1, ctypes.byref(data)))


def sound_file(name, custom=""):
    if name == "arquivo":
        path = Path(custom)
        return path if path.suffix.lower() == ".wav" and path.is_file() else None
    path = resources.ASSETS / "sounds" / f"{name}.wav"
    return path if path.is_file() else None


def play(name, custom=""):
    path = sound_file(name, custom)
    if path:
        try:
            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        except RuntimeError:
            pass
