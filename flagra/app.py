import sys

from PySide6.QtCore import QDir, QLockFile, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication, QPixmap
from PySide6.QtWidgets import QApplication, QMessageBox

from flagra import APP_NAME, VERSION, selftest
from flagra.core import errors, hotkeys, i18n, resources
from flagra.core.config import Config
from flagra.core.i18n import tr
from flagra.services import cleanup, favorites, notifications, storage
from flagra.services.hotkey import GlobalHotkey
from flagra.ui import diagnosis, install_dialog, single_instance, theme
from flagra.ui.components.pictures import file_data
from flagra.ui.session import CaptureSession
from flagra.ui.panel import Panel
from flagra.ui.tray import Tray
from flagra.ui.update_flow import UpdateFlow
from flagra.ui.welcome import Welcome

CLEANUP_EVERY_MS = 6 * 60 * 60 * 1000


class Application:
    def __init__(self, qt, config=None):
        self.qt = qt
        self.config = config or Config()
        self.session = CaptureSession(self.config, self.notify)
        self.hotkey = GlobalHotkey(qt, self.session.start)
        self.gif_hotkey = GlobalHotkey(qt, self.session.start_gif, identifier=2)
        self.panel = None
        self.tray = Tray((
            ("Abrir painel", self.open_panel),
            ("Capturar tela", self.session.start),
            ("Capturar em 3 segundos", lambda: QTimer.singleShot(3000, self.session.start)),
            ("Repetir a última área", lambda: QTimer.singleShot(250, self.session.repeat_area)),
            None,
            ("Sair", qt.quit),
        ), on_click=self.session.start)
        self.updates = UpdateFlow(
            self.config, self.tray, lambda: self.session.busy, qt.quit,
            in_use=lambda: self.session.busy or bool(self.session.pins) or bool(self.session.sharer.active)
            or bool(self.panel and self.panel.isVisible()))
        self.tray.redirect = self.show_in_panel
        self.welcome = None
        self.cleanup_timer = QTimer()
        self.cleanup_timer.timeout.connect(self.clean_old_prints)

    def notify(self, text, warning=False, on_click=None):
        if warning or self.config.get("notificacoes"):
            self.tray.notify(text, warning, on_click, self.config.get("som"), self.config.get("som_arquivo"))

    def register_hotkey(self, name=None):
        name = name or self.config.get("atalho")
        active = self.hotkey.register(*hotkeys.parse(name))
        self.tray.set_hotkey(name if active else None)
        return active

    def register_gif_hotkey(self, name=None):
        name = name or self.config.get("atalho_gif")
        if name == hotkeys.OFF:
            self.gif_hotkey.unregister()
            return True
        return self.gif_hotkey.register(*hotkeys.parse(name))

    def suspend_hotkeys(self):
        self.hotkey.unregister()
        self.gif_hotkey.unregister()

    def resume_hotkeys(self):
        self.register_hotkey()
        self.register_gif_hotkey()

    def open_panel(self, page=None):
        if self.welcome and self.welcome.isVisible():
            self.welcome.raise_()
            self.welcome.activateWindow()
            return
        if not self.panel:
            self.panel = Panel(self)
        self.panel.open(page)

    def show_in_panel(self, text, warning, on_click):
        if not (self.panel and self.panel.isVisible() and self.panel.isActiveWindow()):
            return False
        self.panel.notify(text, warning, on_click)
        return True

    def copy_file(self, path):
        image = QPixmap(str(path))
        if image.isNull():
            self.notify(tr("Não consegui abrir esse print."), warning=True)
            return
        if storage.is_gif(path):
            # como arquivo, para colar com a animação
            QGuiApplication.clipboard().setMimeData(file_data(path))
        else:
            QGuiApplication.clipboard().setPixmap(image)
        self.notify(tr("Copiado. Agora é só colar."))

    def change_language(self, code):
        self.config.set("idioma", code)
        i18n.set_language(code)
        i18n.install_qt_translation()
        self.tray.retranslate()
        if self.panel:
            section = self.panel.settings.current
            self.panel.hide()
            self.panel.deleteLater()
            self.panel = None
            self.open_panel(2)
            self.panel.settings.show_section(section)

    def replace_settings(self, change, done):
        old = self.config.get("atalho"), self.config.get("atalho_gif")
        change()
        busy = []
        if not self.register_hotkey():
            busy.append(self.config.get("atalho"))
            self.config.set("atalho", old[0])
            self.register_hotkey()
        if not self.register_gif_hotkey():
            busy.append(self.config.get("atalho_gif"))
            self.config.set("atalho_gif", old[1])
            self.register_gif_hotkey()
        self.change_language(self.config.get("idioma"))
        if self.panel:
            text = tr("Outro programa já usa {name}. Mantive o atalho de antes.").format(name=", ".join(busy)) if busy else done
            self.panel.notify(text, warning=bool(busy))

    def show_welcome(self):
        self.config.set("boas_vindas", True)
        if self.panel:
            self.panel.hide()
        self.welcome = Welcome(self)
        self.welcome.accepted.connect(lambda: self.open_panel(0))
        self.welcome.show()

    def clean_old_prints(self):
        choice = self.config.get("limpeza")
        if choice == "nunca":
            return
        old = cleanup.expired(self.config.get("pasta"), int(choice), keep=favorites.load(self.config))
        moved = cleanup.recycle(old)
        if moved:
            self.notify(tr("Prints antigos na Lixeira: {count}.").format(count=moved))
            if self.panel and self.panel.isVisible():
                self.panel.gallery.refresh()

    def open_folder(self):
        folder = storage.ensure_folder(self.config.get("pasta"))
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def start(self):
        diagnosis.check_on_start()
        if self.register_hotkey():
            self.notify(tr("Tudo certo. É só apertar {hotkey}.").format(hotkey=self.config.get("atalho")))
        else:
            self.notify(tr("Outro programa está usando o atalho. Troque em Ajustes, no painel, "
                           "ou clique no ícone para capturar."), warning=True)
        if not self.register_gif_hotkey():
            self.notify(tr("Outro programa está usando o atalho do GIF. Troque em Ajustes."), warning=True)
        seen = self.config.get("versao_vista")
        if seen and seen != VERSION:
            self.notify(tr("Atualizado para a versão {version}.").format(version=VERSION))
        self.config.set("versao_vista", VERSION)
        if not seen and not self.config.get("boas_vindas"):
            self.show_welcome()
        self.cleanup_timer.start(CLEANUP_EVERY_MS)
        QTimer.singleShot(5000, self.clean_old_prints)
        self.updates.start()


def main():
    errors.install_log()
    qt = QApplication(sys.argv)
    qt.setQuitOnLastWindowClosed(False)
    theme.apply(qt)
    qt.setApplicationDisplayName(APP_NAME)
    qt.setWindowIcon(resources.icon())
    i18n.set_language(Config().get("idioma"))
    i18n.install_qt_translation()

    if "--autoteste" in sys.argv:
        return selftest.run()

    if install_dialog.handle(sys.argv):
        return 0

    notifications.register_identity(notifications.APP_ID, APP_NAME, resources.ASSETS / "icon.png")

    lock = QLockFile(QDir.temp().filePath("flagra.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        if single_instance.ask_to_open():
            return 0
        QMessageBox.information(None, APP_NAME, tr("O {app} já está aberto. Procure o ícone perto do relógio.").format(app=APP_NAME))
        return 0

    app = Application(qt)
    server = single_instance.listen(qt, app.open_panel)
    app.start()
    if "--painel" in sys.argv:
        app.open_panel()
    return qt.exec()
