from PySide6.QtCore import QPoint, QRect, QUrl
from PySide6.QtGui import QColor, QCursor, QDesktopServices, QGuiApplication, QPainter, QPixmap
from PySide6.QtWidgets import QFileDialog, QMessageBox

from flagra import APP_NAME
from flagra.core.i18n import tr
from flagra.services import desktop, share, storage
from flagra.ui import dialogs
from flagra.ui.overlay import Overlay
from flagra.ui.pin import PinWindow
from flagra.ui.recorder import Recorder
from flagra.ui.text_dialog import TextDialog


class CaptureSession:
    def __init__(self, config, notify):
        self.config = config
        self.notify = notify
        self.overlays = []
        self.asking_path = False
        self.pins = []
        self.recorder = None
        self.reading = None
        self.sharer = share.Sharer()

    @property
    def busy(self):
        return bool(self.overlays) or self.asking_path or self.recorder is not None

    def start(self):
        if self.recorder:
            self.recorder.stop()
            return
        self._open(gif=False)

    def start_gif(self):
        if self.recorder:
            self.recorder.stop()
            return
        self._open(gif=True)

    def _open(self, gif):
        if self.busy:
            return
        shots = [(screen, screen.grabWindow(0)) for screen in QGuiApplication.screens()]
        shots = [(screen, shot) for screen, shot in shots if not shot.isNull()]
        windows = desktop.windows()
        if not shots:
            self.notify(tr("O Windows não deixou fotografar a tela agora. Tente de novo."), warning=True)
            return
        cursor = QCursor.pos()
        self.overlays = [Overlay(self, screen, shot) for screen, shot in shots]
        for overlay in self.overlays:
            area = overlay.screen_of_shot.geometry()
            if self.config.get("ponteiro") and not gif and area.contains(cursor):
                overlay.add_cursor(cursor - area.topLeft())
        for overlay in self.overlays:
            overlay.gif_mode = gif
            overlay.windows = desktop.on_screen(windows, overlay.screen_of_shot)
            overlay.showFullScreen()
        active = next((o for o in self.overlays
                       if o.geometry().contains(QCursor.pos())), self.overlays[0])
        active.raise_()
        active.activateWindow()
        active.setFocus()

    def repeat_area(self):
        if self.busy:
            return
        try:
            x, y, width, height = (int(part) for part in self.config.get("ultima_area").split(","))
        except ValueError:
            self.notify(tr("Faça um recorte primeiro. Depois é só repetir."))
            return
        area = QRect(x, y, width, height)
        self._open(gif=False)
        for overlay in self.overlays:
            screen = overlay.screen_of_shot.geometry()
            if screen.contains(area.center()):
                overlay.selection = area.translated(-screen.topLeft()).intersected(QRect(QPoint(0, 0), screen.size()))
                overlay.refresh()
                overlay.activateWindow()
                overlay.setFocus()
                return
        if self.overlays:
            self.notify(tr("A tela daquele recorte não está ligada. Recorte de novo."), warning=True)

    def edit(self, image):
        if self.busy:
            return
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        size = screen.geometry().size()
        ratio = max(screen.devicePixelRatio(), image.width() / (size.width() * 0.92),
                    image.height() / (size.height() * 0.78))
        canvas = QPixmap(round(size.width() * ratio), round(size.height() * ratio))
        canvas.setDevicePixelRatio(ratio)
        canvas.fill(QColor("#111111"))
        area = QRect(0, 0, round(image.width() / ratio), round(image.height() / ratio))
        area.moveCenter(QRect(0, 0, size.width(), size.height()).center())
        picture = QPixmap(image)
        picture.setDevicePixelRatio(ratio)
        painter = QPainter(canvas)
        painter.drawPixmap(area.topLeft(), picture)
        painter.end()
        overlay = Overlay(self, screen, canvas)
        overlay.locked = True
        overlay.selection = area
        self.overlays = [overlay]
        overlay.showFullScreen()
        overlay.refresh()
        overlay.activateWindow()
        overlay.setFocus()

    def close(self):
        for overlay in self.overlays:
            overlay.close()
            overlay.deleteLater()
        self.overlays = []

    def clear_others(self, keep):
        for overlay in self.overlays:
            if overlay is not keep and not overlay.selection.isEmpty():
                overlay.selection = QRect()
                overlay.reset_shapes()
                overlay.history.clear()
                overlay.undone.clear()
                overlay.picked = None
                overlay.discard_review()
                overlay.refresh()

    def pin(self, image, position):
        self.close()
        window = PinWindow(image, position)
        self.pins.append(window)
        window.destroyed.connect(lambda *_: self.pins.remove(window))
        window.show()

    def review_text(self, image, text):
        if self.reading:
            self.reading.close()
        window = self.reading = TextDialog(image, text)
        window.destroyed.connect(lambda *_: self._forget_text(window))
        window.show()
        window.activateWindow()

    def _forget_text(self, window):
        if self.reading is window:
            self.reading = None

    def record(self, overlay, area):
        screen = overlay.screen_of_shot
        self.close()
        self.recorder = Recorder(screen, area, self.config.get("pasta"), self._recorded,
                                 self.config.get("gif_cliques"), self.config.get("gif_teclas"))
        self.recorder.start()

    def _recorded(self, path, error):
        self.recorder = None
        if error:
            self.notify(error, warning=True)
        elif path:
            self.notify(tr("GIF salvo e copiado. Cole na conversa ou abra em {folder}").format(folder=path.parent))

    def copied(self):
        self.notify(tr("Copiado. Agora é só colar."))

    def publish(self, image):
        if not self._may_publish():
            self._show_again()
            return
        self.close()
        self.notify(tr("Publicando a imagem..."))

        def finished(link, error, review=False):
            clipboard = QGuiApplication.clipboard()
            if error:
                clipboard.setPixmap(image)
                self.notify(tr("{error} A imagem foi copiada, para você não perder.").format(error=error), warning=True)
                return
            share.remember(self.config, link)
            clipboard.setText(link.url)
            if review:
                self.notify(tr("Link copiado, mas ele só abre depois que alguém conferir a imagem."), warning=True)
                return
            self.notify(tr("Link copiado. Clique aqui para abrir."),
                        on_click=lambda: QDesktopServices.openUrl(QUrl(link.url)))

        self.sharer.publish(image, finished)

    def _may_publish(self):
        if self.config.get("link_aceito"):
            return True
        self._step_aside()
        accepted = dialogs.ask(tr("A imagem vai para o site do FlagraShot e quem tiver o link consegue ver, "
                                  "sem senha. Ela sai do ar em 30 dias, e você pode apagar antes em Ajustes, "
                                  "Links.\n\nConfira se não aparece nada particular. Publicar?"))
        self.asking_path = False
        if accepted:
            self.config.set("link_aceito", True)
        return accepted

    def _step_aside(self):
        self.asking_path = True
        for overlay in self.overlays:
            overlay.hide()

    def _show_again(self):
        for overlay in self.overlays:
            overlay.showFullScreen()
            if not overlay.selection.isEmpty():
                overlay.activateWindow()

    def save(self, image):
        extension = self.config.get("formato")
        folder = storage.ensure_folder(self.config.get("pasta"))
        path = str(storage.new_path(folder, extension))
        if not self.config.get("salvar_direto"):
            path = self._ask_path(path, extension)
        saved = storage.write_image(image, path, extension) if path else None
        if saved:
            self.close()
            folder = QUrl.fromLocalFile(str(folder))
            text = tr("Print salvo em {path}")
            if self.config.get("copiar_ao_salvar"):
                QGuiApplication.clipboard().setPixmap(image)
                text = tr("Print salvo e copiado. Está em {path}")
            self.notify(text.format(path=saved),
                        on_click=lambda: QDesktopServices.openUrl(folder))
            return
        if path:
            QMessageBox.warning(None, APP_NAME, tr("Não deu para salvar em:\n{path}").format(path=path))
        self._show_again()

    def _ask_path(self, suggestion, extension):
        self._step_aside()
        filters = ["PNG (*.png)", "JPEG (*.jpg *.jpeg)"]
        if extension == "jpg":
            filters.reverse()
        path, _ = QFileDialog.getSaveFileName(None, tr("Salvar print"), suggestion,
                                              ";;".join(filters))
        self.asking_path = False
        return path
