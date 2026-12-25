import sys
import winreg
from pathlib import Path

from flagra.core import windows

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE = "Flagra"  # não mudar: instalações antigas usam este nome


def command():
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    python = Path(sys.executable).with_name("pythonw.exe")
    script = Path(__file__).resolve().parents[2] / "main.py"
    return f'"{python}" "{script}"'


def is_enabled():
    return windows.read_value(winreg.HKEY_CURRENT_USER, RUN_KEY, RUN_VALUE) == command()


def set_enabled(enabled):
    if enabled:
        windows.write_value(RUN_KEY, RUN_VALUE, command())
    else:
        windows.delete_value(RUN_KEY, RUN_VALUE)
