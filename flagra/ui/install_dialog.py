import subprocess
import sys
import threading
from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QMessageBox, QVBoxLayout, QWidget

from flagra import APP_NAME, VERSION, selftest
from flagra.core import i18n, windows
from flagra.core.i18n import tr
from flagra.services import installer
from flagra.services.updater import SITE_DOWNLOAD_PAGE
from flagra.ui import theme
from flagra.ui.components.controls import Button, Switch
from flagra.ui.components.loader import LoadingPage
from flagra.ui.components.scene import Scene
from flagra.ui.dialogs import ask, tell


class InstallDialog(QDialog):
    finished_install = Signal(str)

    def __init__(self, arguments=()):
        super().__init__()
        self.arguments = arguments
        self.running = False
        self.setWindowTitle(tr("Instalar o {app} {version}").format(app=APP_NAME, version=VERSION))
        self.setFixedSize(680, 420)
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.scene = Scene(width=250)
        outer.addWidget(self.scene)
        self.content = QWidget()
        outer.addWidget(self.content, 1)
        layout = QVBoxLayout(self.content)
        layout.setContentsMargins(36, 36, 32, 28)
        layout.setSpacing(8)
        title = QLabel(f'Flagra<span style="color: {theme.YELLOW}">Shot</span>')
        title.setStyleSheet("font-size: 32px; font-weight: 800;")
        layout.addWidget(title)
        self.text = QLabel(tr("A instalação é só para o seu usuário e não pede senha de administrador."))
        self.text.setWordWrap(True)
        self.text.setStyleSheet(f"font-size: 14px; color: {theme.MUTED};")
        layout.addWidget(self.text)
        layout.addSpacing(14)
        self.desktop = self._option(layout, tr("Colocar um atalho na Área de Trabalho"))
        self.startup = self._option(layout, tr("Abrir sozinho quando o Windows ligar"))
        layout.addStretch()
        folder = QLabel(tr("Pasta: {folder}").format(folder=installer.install_dir()))
        folder.setWordWrap(True)
        folder.setStyleSheet(f"font-size: 11px; color: {theme.MUTED};")
        layout.addWidget(folder)
        layout.addSpacing(8)
        row = QHBoxLayout()
        self.cancel = Button(tr("Cancelar"), "ghost")
        self.cancel.clicked.connect(self.reject)
        self.go = Button(tr("Instalar"), "primary")
        self.go.clicked.connect(self.start)
        row.addWidget(self.cancel)
        row.addStretch()
        row.addWidget(self.go)
        layout.addLayout(row)
        self.loading = LoadingPage(tr("Instalando"))
        outer.addWidget(self.loading, 1)
        self.loading.hide()
        self.finished_install.connect(self.finish)
        self.go.setFocus()

    @staticmethod
    def _option(layout, text):
        row = QHBoxLayout()
        label = QLabel(text)
        label.setStyleSheet("font-size: 14px; font-weight: 600;")
        switch = Switch(True)
        switch.setAccessibleName(text)
        row.addWidget(label, 1)
        row.addWidget(switch)
        layout.addLayout(row)
        return switch

    def start(self):
        self.running = True
        self.scene.hide()
        self.content.hide()
        self.loading.show()
        choices = self.desktop.isChecked(), self.startup.isChecked()
        threading.Thread(target=self._work, args=choices, daemon=True).start()

    def _work(self, desktop, startup):
        error = ""
        try:
            installer.install(sys.executable, desktop, startup)
        except (OSError, subprocess.SubprocessError) as problem:
            error = str(problem) or type(problem).__name__
        self.finished_install.emit(error)

    def finish(self, error):
        self.running = False
        target = installer.install_dir() / "Flagra.exe"
        if error:
            self.hide()
            tell(tr("A instalação não deu certo:\n{error}").format(error=error))
        if target.exists():
            launch(target, () if error else self.arguments)
        self.accept()

    def reject(self):
        # no meio da cópia, fechar deixaria a instalação pela metade
        if not self.running:
            super().reject()


START_WAIT = 8


def launch(target, arguments=()):
    return subprocess.Popen([str(target), *arguments], env=windows.independent_environment())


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
    InstallDialog(["--painel"]).exec()
    return True
