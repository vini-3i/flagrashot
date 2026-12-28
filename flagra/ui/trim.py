from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from flagra import APP_NAME
from flagra.core import i18n
from flagra.core.i18n import tr
from flagra.ui import theme
from flagra.ui.components.controls import Button
from flagra.ui.dialogs import ask

STEP = 100
FRAMES = 8
GRIP = 12


class Strip(QWidget):
    moved = Signal(bool)

    def __init__(self, steps, pictures):
        super().__init__()
        self.steps = steps
        self.pictures = pictures
        self.start, self.end = 0, steps
        self.now = None
        self.at_start = True
        self.setFixedHeight(64)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.SizeHorCursor)

    def _x(self, value):
        return GRIP + (self.width() - 2 * GRIP) * value / self.steps

    def set_edge(self, value):
        if self.at_start:
            self.start = max(0, min(value, self.end - 1))
        else:
            self.end = max(self.start + 1, min(value, self.steps))
        self.now = None
        self.update()
        self.moved.emit(self.at_start)

    def _value(self, x):
        return round((x - GRIP) * self.steps / (self.width() - 2 * GRIP))

    def mousePressEvent(self, event):
        x = event.position().x()
        self.at_start = abs(x - self._x(self.start)) <= abs(x - self._x(self.end))
        self.set_edge(self._value(x))

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton:
            self.set_edge(self._value(event.position().x()))

    def keyPressEvent(self, event):
        step = {Qt.Key_Left: -1, Qt.Key_Right: 1}.get(event.key())
        if step:
            self.set_edge((self.start if self.at_start else self.end) + step)
        elif event.key() in (Qt.Key_Up, Qt.Key_Down):
            self.at_start = event.key() == Qt.Key_Up
            self.update()
        else:
            super().keyPressEvent(event)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        film = QRectF(GRIP, 4, self.width() - 2 * GRIP, self.height() - 8)
        painter.save()
        shape = QPainterPath()
        shape.addRoundedRect(film, 8, 8)
        painter.setClipPath(shape)
        painter.fillRect(film, QColor(theme.RAISED))
        width = film.width() / max(1, len(self.pictures))
        for index, picture in enumerate(self.pictures):
            cell = QRectF(film.left() + index * width, film.top(), width, film.height())
            scale = max(cell.width() / picture.width(), cell.height() / picture.height())
            part = QRectF(0, 0, cell.width() / scale, cell.height() / scale)
            part.moveCenter(QRectF(picture.rect()).center())
            painter.drawPixmap(cell, picture, part)
        left, right = self._x(self.start), self._x(self.end)
        shade = QColor(0, 0, 0, 175)
        painter.fillRect(QRectF(film.left(), film.top(), left - film.left(), film.height()), shade)
        painter.fillRect(QRectF(right, film.top(), film.right() - right, film.height()), shade)
        painter.restore()
        painter.setPen(QPen(QColor(theme.YELLOW), 3))
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(QRectF(left, film.top(), right - left, film.height()))
        for x, active in ((left, self.at_start), (right, not self.at_start)):
            painter.setPen(QPen(QColor(theme.WHITE), 2) if active and self.hasFocus() else Qt.NoPen)
            painter.setBrush(QColor(theme.YELLOW))
            painter.drawRoundedRect(QRectF(x - 7, 2, 14, self.height() - 4), 5, 5)
            painter.setPen(QPen(QColor(theme.BLACK), 2, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(QPointF(x, self.height() / 2 - 7), QPointF(x, self.height() / 2 + 7))
        if self.now is not None:
            x = self._x(self.now)
            painter.setPen(QPen(QColor(theme.WHITE), 2))
            painter.drawLine(QPointF(x, film.top()), QPointF(x, film.bottom()))


class TrimDialog(QDialog):
    def __init__(self, builder):
        super().__init__()
        self.builder = builder
        self.setWindowTitle(APP_NAME)
        self.setWindowFlag(Qt.WindowStaysOnTopHint)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)
        self.preview = QLabel()
        self.preview.setFixedSize(560, 330)
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setStyleSheet(f"background: {theme.SIDE}; border-radius: 14px;")
        layout.addWidget(self.preview)
        steps = max(1, round(builder.duration / STEP))
        moments = (builder.duration * (index + 0.5) / FRAMES for index in range(FRAMES))
        frames = (self.picture(moment) for moment in moments)
        self.strip = Strip(steps, [frame.scaledToHeight(112, Qt.SmoothTransformation)
                                   for frame in frames if frame is not None])
        self.strip.setAccessibleName(tr("Começo") + ", " + tr("Fim"))
        self.strip.moved.connect(self.changed)
        layout.addWidget(self.strip)
        self.length = QLabel()
        self.length.setStyleSheet("font-weight: 700;")
        row = QHBoxLayout()
        discard = Button(tr("Descartar"), "ghost")
        discard.clicked.connect(self.reject)
        self.play_button = Button(tr("Reproduzir"))
        self.play_button.clicked.connect(self.toggle_play)
        save = Button(tr("Salvar GIF"), "primary")
        save.clicked.connect(self.accept)
        row.addWidget(discard)
        row.addStretch()
        row.addWidget(self.length)
        row.addSpacing(12)
        row.addWidget(self.play_button)
        row.addWidget(save)
        layout.addLayout(row)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.moment = 0
        self.changed(True)

    def range(self):
        return self.strip.start * STEP, self.strip.end * STEP

    def changed(self, at_start):
        if self.timer.isActive():
            self.toggle_play()
        start, end = self.range()
        seconds = f"{(end - start) / 1000:.1f}"
        if i18n.current == "pt-BR":
            seconds = seconds.replace(".", ",")
        self.length.setText(tr("Trecho de {seconds} s").format(seconds=seconds))
        self.show_frame(start if at_start else end - 1)

    def picture(self, moment):
        frame = self.builder.frame_at(moment)
        if frame is None:
            return None
        picture = frame.convert("RGB")
        data = picture.tobytes()
        image = QImage(data, picture.width, picture.height, picture.width * 3, QImage.Format_RGB888)
        return QPixmap.fromImage(image.copy())

    def show_frame(self, moment):
        picture = self.picture(moment)
        if picture is not None:
            self.preview.setPixmap(picture.scaled(self.preview.size(), Qt.KeepAspectRatio,
                                                  Qt.SmoothTransformation))

    def toggle_play(self):
        if self.timer.isActive():
            self.timer.stop()
        else:
            self.moment = self.range()[0]
            self.timer.start(STEP)
        self.play_button.setText(tr("Pausar") if self.timer.isActive() else tr("Reproduzir"))

    def tick(self):
        start, end = self.range()
        self.moment = self.moment + STEP if start <= self.moment + STEP < end else start
        self.strip.now = self.moment / STEP
        self.strip.update()
        self.show_frame(self.moment)

    def reject(self):
        if ask(tr("Descartar a gravação?")):
            self.timer.stop()
            super().reject()
