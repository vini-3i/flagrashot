import time

from PySide6.QtCore import QObject, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices

from flagra import APP_NAME, VERSION
from flagra.core.i18n import tr
from flagra.services import updater
from flagra.ui.dialogs import ask

INTERVAL_MS = 10 * 60 * 1000
MENU_PAUSE = 60
RETRY_MS = 60 * 1000
RETRIES = 3
INSTALL_ATTEMPTS = 3
INSTALL_PAUSE = 60 * 60


class UpdateFlow(QObject):
    changed = Signal()

    def __init__(self, config, tray, is_busy, quit_app, in_use=None):
        super().__init__()
        self.config = config
        self.tray = tray
        self.is_busy = is_busy
        self.quit_app = quit_app
        self.in_use = in_use or is_busy
        self.automatic = False
        self.release = None
        self.manual = False
        self.downloading = False
        self.last_check = None
        self.retries = RETRIES
        self.updater = updater.Updater(self)
        self.updater.available.connect(self._available)
        self.updater.up_to_date.connect(self._up_to_date)
        self.updater.failed.connect(self._failed)
        self.updater.download_failed.connect(self._download_failed)
        self.updater.downloaded.connect(self._downloaded)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._check_automatically)

    def start(self):
        updater.remove_old_downloads()
        QTimer.singleShot(5000, self._check_automatically)
        self.timer.start(INTERVAL_MS)
        self.tray.menu.aboutToShow.connect(self._check_on_menu)

    def _check_automatically(self):
        if self.config.get("verificar_atualizacoes") and not self.downloading:
            self.last_check = time.monotonic()
            self.updater.check()

    def _check_on_menu(self):
        if self.last_check is None or time.monotonic() - self.last_check >= MENU_PAUSE:
            self._check_automatically()

    def check_now(self):
        self.manual = True
        self.tray.notify(tr("Procurando versão nova..."))
        self.updater.check()

    def offer(self):
        if not self.release or self.is_busy():
            return
        if not updater.can_self_update():
            self._open_download_page()
            return
        if ask(tr("Quer atualizar para a versão {new} agora?\n\nO {app} fecha e abre de novo sozinho.")
               .format(new=self.release.version, app=APP_NAME)):
            self.downloading = True
            self.automatic = False
            self.tray.notify(tr("Baixando a atualização. Já volto."))
            self.updater.download(self.release)

    def _available(self, release):
        announce = self.manual or self.release is None or self.release.version != release.version
        self.manual = False
        self.retries = RETRIES
        self.release = release
        self.tray.offer_update(release.version, self.offer)
        self.changed.emit()
        if self.downloading or self._install_alone(release):
            return
        if not announce:
            return
        text = tr("Atualização: saiu a versão {new}. Clique aqui para instalar.")
        self.tray.notify(text.format(new=release.version),
                         on_click=self.offer)

    def _install_alone(self, release):
        if (not updater.can_self_update() or self.in_use()
                or not self.config.get("atualizar_sozinho")
                or not self._may_try(release.version)):
            return False
        self.downloading = self.automatic = True
        self.updater.download(release)
        return True

    def _may_try(self, version):
        if self.config.get("versao_tentada") != version:
            return True
        return (self.config.get("tentativas") < INSTALL_ATTEMPTS
                and time.time() - self.config.get("tentada_em") >= INSTALL_PAUSE)

    def _remember_attempt(self, version):
        same = self.config.get("versao_tentada") == version
        self.config.set("tentativas", self.config.get("tentativas") + 1 if same else 1)
        self.config.set("versao_tentada", version)
        self.config.set("tentada_em", int(time.time()))

    def _open_download_page(self):
        QDesktopServices.openUrl(QUrl(updater.SITE_DOWNLOAD_PAGE))

    def _up_to_date(self):
        self.retries = RETRIES
        if self.manual:
            self.tray.notify(tr("Você já está com a versão mais nova, a {version}.").format(version=VERSION))
        self.manual = False

    def _failed(self, message):
        if self.manual:
            self.tray.notify(message, warning=True)
        elif self.retries:
            self.retries -= 1
            QTimer.singleShot(RETRY_MS, self._check_automatically)
        self.manual = False

    def _download_failed(self, message):
        self.downloading = False
        self.tray.notify(message + " " + tr("Clique aqui para baixar pelo site."), warning=True,
                         on_click=self._open_download_page)

    def _downloaded(self, path):
        self.downloading = False
        if self.automatic and self.in_use():
            return
        if self.release:
            self._remember_attempt(self.release.version)
        try:
            updater.run_installer(path)
        except OSError as error:
            self.tray.notify(tr("O instalador não abriu: {error}").format(error=error) + " "
                             + tr("Clique aqui para baixar pelo site."), warning=True,
                             on_click=self._open_download_page)
            return
        self.quit_app()
