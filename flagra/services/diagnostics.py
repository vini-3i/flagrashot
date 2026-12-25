import csv
import ctypes
import io
import os
import struct
import winreg
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from flagra.core import windows
from flagra.core.i18n import tr
from flagra.services import startup

PRTSC_SCANCODE = 0xE037
CAPTURE_APPS = {"lightshot.exe": "Lightshot", "sharex.exe": "ShareX",
                "greenshot.exe": "Greenshot", "flameshot.exe": "Flameshot",
                "picpick.exe": "PicPick", "snagit32.exe": "Snagit"}
LAYOUT_KEY = r"SYSTEM\CurrentControlSet\Control\Keyboard Layout"
KEYBOARD_KEY = r"Control Panel\Keyboard"
SNIPPING_VALUE = "PrintScreenKeyForSnippingEnabled"


@dataclass
class Problem:
    ident: str
    question: str
    fix: Callable[[], str]



def running_capture_apps():
    out = windows.run("tasklist.exe", "/fo", "csv", "/nh", text=True, errors="replace").stdout
    names = {row[0].lower() for row in csv.reader(io.StringIO(out)) if row}
    return sorted(names & CAPTURE_APPS.keys())


def close_app(exe):
    name = CAPTURE_APPS[exe]
    if windows.run("taskkill.exe", "/f", "/im", exe).returncode:
        raise OSError(tr("Não consegui fechar o {name}. Feche pelo ícone da bandeja.").format(name=name))
    return tr("{name} fechado. Se ele voltar ao ligar o PC, desative-o em "
              "Gerenciador de Tarefas > Aplicativos de inicialização.").format(name=name)


def remove_prtsc_mapping(data):
    if not data or len(data) < 16:
        return False, data
    count = struct.unpack_from("<I", data, 8)[0]
    entries = [data[i:i + 4] for i in range(12, min(8 + 4 * count, len(data)), 4)]
    kept = [e for e in entries
            if len(e) == 4 and struct.unpack("<HH", e)[1] != PRTSC_SCANCODE]
    if len(kept) == len(entries):
        return False, data
    if not kept:
        return True, None
    return True, data[:8] + struct.pack("<I", len(kept) + 1) + b"".join(kept) + bytes(4)


def fix_mapping(old, new):
    backup = Path(os.environ["LOCALAPPDATA"]) / "Flagra"
    backup.mkdir(parents=True, exist_ok=True)
    (backup / "scancode_map_original.txt").write_text(old.hex(), encoding="ascii")
    target = rf'"HKLM\{LAYOUT_KEY}" /v "Scancode Map"'
    args = (f"delete {target} /f" if new is None
            else f"add {target} /t REG_BINARY /d {new.hex()} /f")
    if ctypes.windll.shell32.ShellExecuteW(
            None, "runas", windows.system_exe("reg.exe"), args, None, 0) <= 32:
        raise OSError(tr("A permissão de administrador foi negada."))
    return tr("Depois de confirmar como administrador, reinicie o PC para a tecla voltar.")


def disable_snipping():
    windows.write_value(KEYBOARD_KEY, SNIPPING_VALUE, 0, winreg.REG_DWORD)
    return tr("Opção desativada. Se o PrtSc ainda não responder, saia da conta e entre de novo.")


def enable_startup():
    startup.set_enabled(True)
    return tr("Feito. Ele vai abrir junto com o Windows.")


def find_problems(include_startup=False):
    problems = [Problem(
        exe,
        tr("O {name} está aberto e pode pegar o PrtSc antes do FlagraShot.\n\n"
           "Posso fechar o {name} agora?").format(name=CAPTURE_APPS[exe]),
        lambda exe=exe: close_app(exe)) for exe in running_capture_apps()]

    old = windows.read_value(winreg.HKEY_LOCAL_MACHINE, LAYOUT_KEY, "Scancode Map")
    blocked, new = remove_prtsc_mapping(old)
    if blocked:
        problems.append(Problem(
            "scancode",
            tr("O registro do Windows está remapeando ou desativando a tecla PrtSc.\n\n"
               "Posso restaurar a tecla? (pede permissão de administrador e reinício)"),
            lambda: fix_mapping(old, new)))

    if windows.read_value(winreg.HKEY_CURRENT_USER, KEYBOARD_KEY, SNIPPING_VALUE) != 0:
        problems.append(Problem(
            "snipping",
            tr("O Windows pode estar guardando o PrtSc para a Ferramenta de Captura.\n\n"
               "Posso desligar essa opção para o FlagraShot usar a tecla?"),
            disable_snipping))

    if include_startup and not startup.is_enabled():
        problems.append(Problem(
            "startup",
            tr("O FlagraShot não abre com o Windows. Depois de reiniciar, o PrtSc não vai "
               "fazer nada.\n\nPosso deixar ele abrir sozinho?"),
            enable_startup))
    return problems
