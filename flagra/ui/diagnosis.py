import ctypes
import subprocess
from ctypes import wintypes

from PySide6.QtCore import QEventLoop, QSettings, Qt, QTimer
from PySide6.QtWidgets import QMessageBox

from flagra.core.i18n import tr
from flagra.services import diagnostics
from flagra.ui.dialogs import ask, tell



def wait_for_prtsc(seconds=10):
    user32 = ctypes.WinDLL("user32")
    kernel32 = ctypes.WinDLL("kernel32")
    hook_type = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM,
                                   wintypes.LPARAM)
    user32.SetWindowsHookExW.restype = ctypes.c_void_p
    user32.SetWindowsHookExW.argtypes = [ctypes.c_int, hook_type, ctypes.c_void_p, wintypes.DWORD]
    user32.CallNextHookEx.restype = ctypes.c_ssize_t
    user32.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, wintypes.WPARAM,
                                      wintypes.LPARAM]
    user32.UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]
    kernel32.GetModuleHandleW.restype = ctypes.c_void_p

    loop = QEventLoop()
    seen = []

    def on_key(code, wparam, lparam):
        # só compara com o PrtSc, nenhuma tecla é guardada
        if code == 0 and ctypes.cast(lparam, ctypes.POINTER(wintypes.DWORD))[0] == 0x2C:
            seen.append(True)
            QTimer.singleShot(0, loop.quit)
            return 1
        return user32.CallNextHookEx(None, code, wparam, lparam)

    callback = hook_type(on_key)
    hook = user32.SetWindowsHookExW(13, callback, kernel32.GetModuleHandleW(None), 0)
    if not hook:
        return False
    notice = QMessageBox(QMessageBox.Information, "FlagraShot",
                         tr("Aperte a tecla PrtSc agora (tenho {seconds} segundos).").format(seconds=seconds),
                         QMessageBox.Cancel)
    notice.setWindowFlag(Qt.WindowStaysOnTopHint)
    notice.finished.connect(loop.quit)
    QTimer.singleShot(seconds * 1000, loop.quit)
    try:
        notice.show()
        loop.exec()
    finally:
        user32.UnhookWindowsHookEx(hook)
        notice.close()
    return bool(seen)



def offer_fixes(problems, settings, remember_refusals):
    for problem in problems:
        if not ask(problem.question):
            if remember_refusals:
                settings.setValue(f"recusado/{problem.ident}", True)
            continue
        try:
            tell(problem.fix())
        except (OSError, subprocess.SubprocessError) as error:
            tell(str(error))


def check_on_start():
    settings = QSettings("Flagra", "Flagra")
    try:
        problems = diagnostics.find_problems()
    except (OSError, subprocess.SubprocessError):
        return
    pending = [p for p in problems
               if not settings.value(f"recusado/{p.ident}", False, type=bool)]
    offer_fixes(pending, settings, remember_refusals=True)


def run_diagnosis():
    try:
        problems = diagnostics.find_problems(include_startup=True)
    except (OSError, subprocess.SubprocessError) as error:
        tell(tr("Não deu para verificar o computador:\n{error}").format(error=error))
        return
    offer_fixes(problems, QSettings("Flagra", "Flagra"), False)
    if not ask(tr("Quer testar a tecla PrtSc agora?")):
        return
    if wait_for_prtsc():
        tell(tr("A tecla está chegando no Windows. Se mesmo assim nada abrir, feche o "
                "FlagraShot e abra de novo."))
    else:
        tell(tr("A tecla não chegou. Em notebook, tente Fn + PrtSc e olhe o programa do seu "
                "teclado. Enquanto isso, um clique no ícone perto do relógio também captura."))
