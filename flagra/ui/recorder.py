import ctypes
import threading
import time

from PySide6.QtCore import QElapsedTimer, QMimeData, QObject, QPoint, QPointF, QRect, QRectF, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QCursor, QGuiApplication, QImage, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

from flagra.core.i18n import tr
from flagra.services import inputs, storage
from flagra.services.gif import GifBuilder
from flagra.ui.shapes import cursor_polygon
from flagra.ui.trim import TrimDialog
from flagra.ui.components.glass import round_corners
from flagra.ui.theme import BLACK, HOVER, MUTED, RED, TOOLBAR_STYLE, WHITE, YELLOW

FRAME_MS = 100
COUNTDOWN = 3
COUNTDOWN_TEXT = "Começa em {}. O GIF não esconde senhas."
MAX_SECONDS = 30
MAX_SIDE = 960
BORDER = 3
EXCLUDE_FROM_CAPTURE = 0x11  # WDA_EXCLUDEFROMCAPTURE
WATCH_MS = 20
CLICK_SHOWN, KEYS_SHOWN = 0.45, 1.2


def hide_from_capture(widget):
    ctypes.windll.user32.SetWindowDisplayAffinity(int(widget.winId()), EXCLUDE_FROM_CAPTURE)


def make_frame(area):
    outer = area.adjusted(-BORDER, -BORDER, BORDER, BORDER)
    strips = []
    for rect in (QRect(outer.left(), outer.top(), outer.width(), BORDER),
                 QRect(outer.left(), area.bottom() + 1, outer.width(), BORDER),
                 QRect(outer.left(), area.top(), BORDER, area.height()),
                 QRect(area.right() + 1, area.top(), BORDER, area.height())):
        strip = QWidget(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                        | Qt.WindowTransparentForInput)
        strip.setAttribute(Qt.WA_StyledBackground)
        strip.setAttribute(Qt.WA_ShowWithoutActivating)
        strip.setStyleSheet(f"background: {RED};")
        strip.setGeometry(rect)
        strips.append(strip)
    return strips


class Dial(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(26, 26)
        self.part = 0.0
        self.live = False

    def show_part(self, part, live):
        self.part, self.live = part, live
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        ring = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        painter.setPen(QPen(QColor(HOVER), 3))
        painter.drawEllipse(ring)
        painter.setPen(QPen(QColor(YELLOW), 3, Qt.SolidLine, Qt.RoundCap))
        painter.drawArc(ring, 90 * 16, -round(360 * 16 * self.part))
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(RED if self.live else MUTED))
        painter.drawEllipse(ring.center(), 5, 5)


class Recorder(QObject):
    _written = Signal(str)

    def __init__(self, screen, area, folder, finished, clicks=False, keys=False):
        super().__init__()
        self.screen = screen
        self.area = area
        self.folder = folder
        self.finished = finished
        self.builder = GifBuilder()
        self.clock = QElapsedTimer()
        self.total = 0
        self.path = None
        self.saving = False
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.capture)
        self.seconds_left = COUNTDOWN
        self.countdown = QTimer(self)
        self.countdown.setInterval(1000)
        self.countdown.timeout.connect(self._tick)
        self._written.connect(self._done)
        self.show_clicks, self.show_keys = clicks, keys
        self.clicks = []
        self.keys = ("", 0.0)
        self.was_down = False
        self.dialog = None
        self.watcher = QTimer(self)
        self.watcher.timeout.connect(self.watch)
        self._build_windows()

    def _build_windows(self):
        screen = self.screen.geometry()
        on_screen = self.area.translated(screen.topLeft())
        self.frame = make_frame(on_screen)
        self.bar = QWidget(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.bar.setObjectName("toolbar")
        self.bar.setAttribute(Qt.WA_StyledBackground)
        self.bar.setAttribute(Qt.WA_ShowWithoutActivating)
        self.bar.setStyleSheet(TOOLBAR_STYLE + "QWidget#toolbar { border-radius: 8px; }")
        layout = QHBoxLayout(self.bar)
        layout.setContentsMargins(12, 7, 8, 7)
        layout.setSpacing(8)
        self.dial = Dial()
        layout.addWidget(self.dial)
        self.label = QLabel(tr(COUNTDOWN_TEXT).format(COUNTDOWN))
        self.label.setStyleSheet(f"color: {WHITE};")
        layout.addWidget(self.label)
        self.pause_button = QPushButton(tr("Continuar"))
        self.pause_button.setObjectName("secondary")
        self.pause_button.clicked.connect(self.toggle_pause)
        layout.addWidget(self.pause_button)
        self.stop_button = QPushButton(tr("Parar e salvar"))
        self.stop_button.setObjectName("primary")
        self.stop_button.clicked.connect(self.stop)
        self.cancel_button = QPushButton(tr("Cancelar"))
        self.cancel_button.setObjectName("secondary")
        self.cancel_button.clicked.connect(self.cancel)
        self.trim_button = QPushButton(tr("Parar e cortar"))
        self.trim_button.setObjectName("secondary")
        self.trim_button.clicked.connect(lambda _=False: self.stop(trim=True))
        layout.addWidget(self.stop_button)
        layout.addWidget(self.trim_button)
        layout.addWidget(self.cancel_button)
        self.bar.adjustSize()
        self.pause_button.setMinimumWidth(self.pause_button.width())
        self.pause_button.setText(tr("Pausar"))
        x = max(screen.left(), min(on_screen.right() - self.bar.width(), screen.right() - self.bar.width()))
        y = on_screen.bottom() + 10
        if y + self.bar.height() > screen.bottom():
            y = max(screen.top() + 8, on_screen.top() - self.bar.height() - 10)
        self.bar.move(x, y)

    def start(self):
        for widget in (*self.frame, self.bar):
            hide_from_capture(widget)
            widget.show()
        round_corners(self.bar)
        self.stop_button.setEnabled(False)
        self.trim_button.setEnabled(False)
        self.pause_button.setEnabled(False)
        self.label.setText(tr(COUNTDOWN_TEXT).format(self.seconds_left))
        self.countdown.start()

    def _tick(self):
        self.seconds_left -= 1
        if self.seconds_left > 0:
            self.label.setText(tr(COUNTDOWN_TEXT).format(self.seconds_left))
            return
        self.countdown.stop()
        self.stop_button.setEnabled(True)
        self.trim_button.setEnabled(True)
        self.pause_button.setEnabled(True)
        self._begin()

    def _begin(self):
        self.clock.start()
        self.capture()
        self.timer.start(FRAME_MS)
        if self.show_clicks or self.show_keys:
            self.watcher.start(WATCH_MS)

    def watch(self):
        now = time.monotonic()
        if self.show_clicks:
            held = inputs.down(inputs.LEFT) or inputs.down(inputs.RIGHT)
            if held and not self.was_down and self.timer.isActive():
                self.clicks.append((QCursor.pos(), now))
            self.was_down = held
        if self.show_keys:
            pressed = inputs.shortcut()
            if pressed:
                self.keys = (pressed, now + KEYS_SHOWN)

    def _progress(self):
        self.dial.show_part(self.total / (MAX_SECONDS * 1000), True)
        text = tr("Gravando {seconds} s (máximo {limit})")
        return text.format(seconds=self.total // 1000, limit=MAX_SECONDS)

    def toggle_pause(self):
        if self.timer.isActive():
            self.timer.stop()
            self.pause_button.setText(tr("Continuar"))
            self.dial.show_part(self.dial.part, False)
            self.label.setText(tr("Pausado em {seconds} s").format(seconds=self.total // 1000))
            return
        self.clock.restart()
        self.timer.start(FRAME_MS)
        self.pause_button.setText(tr("Pausar"))
        self.label.setText(self._progress())

    def capture(self):
        r = self.area
        shot = self.screen.grabWindow(0, r.x(), r.y(), r.width(), r.height())
        if shot.isNull():
            return
        image = shot.toImage().convertToFormat(QImage.Format_RGB888)
        image.setDevicePixelRatio(1)
        self._draw_cursor(image)
        self._draw_inputs(image)
        if max(image.width(), image.height()) > MAX_SIDE:
            image = image.scaled(MAX_SIDE, MAX_SIDE, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            image = image.convertToFormat(QImage.Format_RGB888)
        elapsed = self.clock.restart() if self.total else FRAME_MS
        self.add(image, elapsed or FRAME_MS)
        self.label.setText(self._progress())
        if self.total >= MAX_SECONDS * 1000:
            self.stop()

    def add(self, image, milliseconds):
        width, height, stride = image.width(), image.height(), image.bytesPerLine()
        data = bytes(image.constBits())
        rgb = b"".join(data[y * stride:y * stride + width * 3] for y in range(height))
        self.builder.add(width, height, rgb, milliseconds)
        self.total += milliseconds

    def _draw_cursor(self, image):
        local = QCursor.pos() - self.screen.geometry().topLeft() - self.area.topLeft()
        if not QRect(QPoint(0, 0), self.area.size()).contains(local):
            return
        scale = image.width() / self.area.width()
        tip = QPointF(local) * scale
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor(BLACK), scale))
        painter.setBrush(QColor(WHITE))
        painter.drawPolygon(cursor_polygon(tip, scale))
        painter.end()

    def _draw_inputs(self, image):
        now = time.monotonic()
        self.clicks = [(pos, when) for pos, when in self.clicks if now - when < CLICK_SHOWN]
        keys, until = self.keys
        if not self.clicks and not (keys and now < until):
            return
        scale = image.width() / self.area.width()
        origin = self.screen.geometry().topLeft() + self.area.topLeft()
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing)
        for pos, when in self.clicks:
            radius = (10 + 40 * (now - when)) * scale
            painter.setPen(QPen(QColor(BLACK), 5 * scale))
            painter.setBrush(Qt.NoBrush)
            painter.drawEllipse(QPointF(pos - origin) * scale, radius, radius)
            painter.setPen(QPen(QColor(YELLOW), 3 * scale))
            painter.drawEllipse(QPointF(pos - origin) * scale, radius, radius)
        if keys and now < until:
            font = painter.font()
            font.setPixelSize(max(12, round(18 * scale)))
            font.setBold(True)
            painter.setFont(font)
            box = painter.fontMetrics().boundingRect(keys).adjusted(-14, -7, 14, 7)
            box.moveCenter(QPoint(image.width() // 2, image.height() - box.height()))
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(BLACK))
            painter.drawRoundedRect(box, 8, 8)
            painter.setPen(QColor(WHITE))
            painter.drawText(box, Qt.AlignCenter, keys)
        painter.end()

    def _close_windows(self):
        self.countdown.stop()
        self.timer.stop()
        self.watcher.stop()
        for widget in (*self.frame, self.bar):
            widget.hide()
            widget.deleteLater()

    def cancel(self):
        if self.saving:
            return
        self.saving = True
        self._close_windows()
        self.finished(None, None)

    def stop(self, trim=False):
        if self.saving:
            if self.dialog:
                self.dialog.raise_()
                self.dialog.activateWindow()
            return
        if not self.total:
            self.cancel()
            return
        self.saving = True
        self._close_windows()
        if trim:
            self.dialog = TrimDialog(self.builder)
            self.dialog.accepted.connect(self._trimmed)
            self.dialog.rejected.connect(lambda: self.finished(None, None))
            self.dialog.show()
            self.dialog.activateWindow()
            return
        self._save()

    def _trimmed(self):
        self.builder.trim(*self.dialog.range())
        self.dialog = None
        self._save()

    def _save(self):
        folder = storage.ensure_folder(self.folder)
        self.path = storage.new_path(folder, "gif")
        threading.Thread(target=self._write, daemon=True).start()

    def _write(self):
        try:
            self.builder.save(self.path)
            self._written.emit("")
        except (OSError, ValueError) as error:
            self.path.unlink(missing_ok=True)
            self._written.emit(tr("Não deu para salvar o GIF: {error}").format(error=error))

    def _done(self, error):
        if error:
            self.finished(None, error)
            return
        data = QMimeData()
        data.setUrls([QUrl.fromLocalFile(str(self.path))])
        QGuiApplication.clipboard().setMimeData(data)
        self.finished(self.path, None)
