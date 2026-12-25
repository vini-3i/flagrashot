import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QLabel, QMessageBox,
                               QVBoxLayout)

from flagra import APP_NAME, VERSION, selftest
from flagra.core import i18n, resources, windows
from flagra.core.i18n import tr
from flagra.services import installer
from flagra.services.updater import SITE_DOWNLOAD_PAGE
from flagra.ui.dialogs import ask


class InstallDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(tr("Instalar o {app} {version}").format(app=APP_NAME, version=VERSION))
        layout = QVBoxLayout(self)
        banner = QLabel()
        banner.setPixmap(resources.pixmap("install" if i18n.current == "pt-BR" else "install_en"))
        layout.addWidget(banner, alignment=Qt.AlignCenter)
        label = QLabel(tr("A instalação é só para o seu usuário e não pede senha de "
                          "administrador.\nPasta: {folder}").format(folder=installer.install_dir()))
        label.setWordWrap(True)
        layout.addWidget(label)
        self.desktop = QCheckBox(tr("Colocar um atalho na Área de Trabalho"))
        self.startup = QCheckBox(tr("Abrir sozinho quando o Windows ligar"))
        for box in (self.desktop, self.startup):
            box.setChecked(True)
            layout.addWidget(box)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText(tr("Instalar"))
        buttons.button(QDialogButtonBox.Ok).setObjectName("primary")
        buttons.button(QDialogButtonBox.Cancel).setText(tr("Cancelar"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


START_WAIT = 8


def launch(target, arguments=()):
    return subprocess.Popen([str(target), *arguments], env=windows.independent_environment())


def install_and_launch(desktop, startup, arguments=()):
    target = installer.install_dir() / "Flagra.exe"
    try:
        installer.install(sys.executable, desktop, startup)
    except (OSError, subprocess.SubprocessError) as error:
        QMessageBox.critical(None, APP_NAME, tr("A instalação não deu certo:\n{error}").format(error=error))
        if target.exists():
            launch(target)
        return
    launch(target, arguments)


def update():
    target = installer.install_dir() / "Flagra.exe"
    language = i18n.current
    passed = selftest.run() == 0
    i18n.set_language(language)
    i18n.install_qt_translation()
    if not passed:
        _keep_current(target, tr("A versão nova não passou na conferência, então mantive a atual."))
        return
    try:
        installer.install(sys.executable, installer.has_desktop_shortcut(), False)
        process = launch(target)
    except (OSError, subprocess.SubprocessError):
        _roll_back(target)
        return
    try:
        failed = process.wait(timeout=START_WAIT) != 0
    except subprocess.TimeoutExpired:
        failed = False
    if failed or not target.exists():
        _roll_back(target)


def _roll_back(target):
    try:
        installer.restore(target)
    except OSError:
        pass
    _keep_current(target, tr("A versão nova não abriu, então voltei para a anterior."))


def _keep_current(target, message):
    if target.exists():
        launch(target)
    else:
        message = tr("A atualização não deu certo. Baixe de novo em {page}").format(page=SITE_DOWNLOAD_PAGE)
    QMessageBox.warning(None, APP_NAME, message)

def handle(argv):
    if not getattr(sys, "frozen", False):
        return False
    if "--desinstalar" in argv:
        if ask(tr("Quer mesmo remover o {app}? Seus prints continuam no computador.")
               .format(app=APP_NAME)):
            installer.uninstall()
        return True
    if "--atualizar" in argv:
        update()
        return True
    if "setup" not in Path(sys.executable).stem.lower():
        return False
    dialog = InstallDialog()
    if dialog.exec():
        install_and_launch(dialog.desktop.isChecked(), dialog.startup.isChecked(), ["--painel"])
    return True
