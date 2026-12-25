import os
import shutil
import subprocess
import sys
import time
import winreg
from pathlib import Path

from PySide6.QtCore import QStandardPaths

from flagra import APP_NAME, VERSION
from flagra.core import errors, windows
from flagra.services import startup

LEGACY_NAME = "Flagra"
UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Flagra"


def install_dir():
    return Path(os.environ["LOCALAPPDATA"]) / "Programs" / "Flagra"


def shortcut_paths(desktop, name=APP_NAME):
    places = [QStandardPaths.ApplicationsLocation]
    if desktop:
        places.append(QStandardPaths.DesktopLocation)
    return [Path(QStandardPaths.writableLocation(p)) / f"{name}.lnk" for p in places]


def make_shortcut(link, target):
    script = ("$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:FLAGRA_LINK);"
              "$s.TargetPath = $env:FLAGRA_TARGET; $s.Save()")
    env = dict(os.environ, FLAGRA_LINK=str(link), FLAGRA_TARGET=str(target))
    windows.run(r"WindowsPowerShell\v1.0\powershell.exe", "-NoProfile", "-NonInteractive",
               "-Command", script, env=env, check=True)


def remove_shortcuts(name):
    for link in shortcut_paths(True, name):
        link.unlink(missing_ok=True)


def has_desktop_shortcut():
    return any(shortcut_paths(True, name)[-1].exists() for name in (APP_NAME, LEGACY_NAME))


def close_installed():
    windows.run("taskkill.exe", "/f", "/im", "Flagra.exe")


def _retry(action, attempts):
    for attempt in range(attempts):
        try:
            return action()
        except PermissionError:
            if attempt == attempts - 1:
                raise
            time.sleep(0.5)


def backup_of(target):
    return target.with_name(target.name + ".old")


def copy_when_free(source, target, attempts=20):
    partial = target.with_name(target.name + ".new")
    old = backup_of(target)
    shutil.copy2(source, partial)
    try:
        if partial.stat().st_size != Path(source).stat().st_size:
            raise OSError("cópia incompleta")
        if target.exists():
            # renomear funciona com o arquivo em uso, substituir não
            _retry(lambda: os.replace(target, old), attempts)
        try:
            _retry(lambda: os.replace(partial, target), attempts)
        except OSError:
            if old.exists():
                os.replace(old, target)
            raise
    finally:
        partial.unlink(missing_ok=True)


def restore(target):
    old = backup_of(target)
    if not old.exists():
        return False
    _retry(lambda: os.replace(old, target), 20)
    return True


def _extra(action):
    try:
        action()
    except (OSError, subprocess.SubprocessError):
        errors.write(*sys.exc_info())


def install(source, desktop, with_windows):
    folder = install_dir()
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "Flagra.exe"
    _extra(close_installed)
    copy_when_free(source, target)
    for link in shortcut_paths(desktop):
        _extra(lambda link=link: make_shortcut(link, target))
    _extra(lambda: remove_shortcuts(LEGACY_NAME))
    _extra(lambda: _register(folder, target))
    if with_windows:
        _extra(lambda: windows.write_value(startup.RUN_KEY, startup.RUN_VALUE, f'"{target}"'))
    return target


def _register(folder, target):
    for name, value in (("DisplayName", APP_NAME), ("DisplayVersion", VERSION),
                        ("Publisher", APP_NAME), ("DisplayIcon", str(target)),
                        ("InstallLocation", str(folder)),
                        ("UninstallString", f'"{target}" --desinstalar')):
        windows.write_value(UNINSTALL_KEY, name, value)
    for name in ("NoModify", "NoRepair"):
        windows.write_value(UNINSTALL_KEY, name, 1, winreg.REG_DWORD)

def uninstall():
    remove_shortcuts(APP_NAME)
    remove_shortcuts(LEGACY_NAME)
    startup.set_enabled(False)
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY)
    except FileNotFoundError:
        pass
    windows.run("taskkill.exe", "/f", "/im", "Flagra.exe", "/fi", f"PID ne {os.getpid()}",
               "/fi", f"PID ne {os.getppid()}")
    # um .exe aberto não se apaga
    subprocess.Popen([windows.system_exe("cmd.exe"), "/d", "/c",
                      r"%SystemRoot%\System32\ping.exe -n 4 127.0.0.1 >nul "
                      "& del /f /q Flagra.exe Flagra.exe.old Flagra.exe.new & cd .. & rmdir Flagra"],
                     cwd=install_dir(), creationflags=windows.NO_WINDOW)
