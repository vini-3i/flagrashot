import ctypes
import os
import subprocess
import winreg
from ctypes import wintypes
from pathlib import Path

NO_WINDOW = subprocess.CREATE_NO_WINDOW


def system_exe(name):
    # caminho completo, para um .exe falso em Downloads não rodar no lugar
    buffer = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
    ctypes.windll.kernel32.GetSystemDirectoryW(buffer, len(buffer))
    return str(Path(buffer.value) / name)


def run(program, *args, **options):
    options.setdefault("timeout", 30)
    return subprocess.run([system_exe(program), *args], capture_output=True,
                          creationflags=NO_WINDOW, **options)


def independent_environment():
    return dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")


def read_value(root, key, name):
    try:
        with winreg.OpenKey(root, key) as handle:
            return winreg.QueryValueEx(handle, name)[0]
    except OSError:
        return None


def write_value(key, name, value, kind=winreg.REG_SZ):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key) as handle:
        winreg.SetValueEx(handle, name, 0, kind, value)


def delete_value(key, name):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as handle:
            winreg.DeleteValue(handle, name)
    except FileNotFoundError:
        pass
