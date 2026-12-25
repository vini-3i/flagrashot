from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QSlider, QVBoxLayout

from flagra import APP_NAME
from flagra.core import i18n
from flagra.core.i18n import tr
from flagra.ui.components.controls import Button
from flagra.ui.dialogs import ask

STEP = 100


class TrimDialog(QDialog):
    def __init__(self, builder):
        super().__init__()
        self.builder = builder
        self.setWindowTitle(APP_NAME)
        self.setWindowFlag(Qt.WindowStaysOnTopHint)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(10)
        self.preview = QLabel()
        self.preview.setFixedSize(520, 320)
        self.preview.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.preview)
        steps = max(1, round(builder.duration / STEP))
        self.start, self.end = QSlider(Qt.Horizontal), QSlider(Qt.Horizontal)
        for slider, name, value in ((self.start, "Começo", 0), (self.end, "Fim", steps)):
            row = QHBoxLayout()
            title = QLabel(tr(name))
            title.setFixedWidth(60)
            slider.setRange(0, steps)
            slider.setValue(value)
            slider.valueChanged.connect(lambda _=0, moved=slider: self.changed(moved))
            row.addWidget(title)
            row.addWidget(slider, 1)
            layout.addLayout(row)
        self.length = QLabel()
        self.length.setObjectName("muted")
        self.length.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.length)
        row = QHBoxLayout()
        discard = Button(tr("Descartar"), "ghost")
        discard.clicked.connect(self.reject)
        self.play_button = Button(tr("Reproduzir"))
        self.play_button.clicked.connect(self.toggle_play)
        save = Button(tr("Salvar GIF"), "primary")
        save.clicked.connect(self.accept)
        row.addWidget(discard)
        row.addStretch()
        row.addWidget(self.play_button)
        row.addWidget(save)
        layout.addLayout(row)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.moment = 0
        self.changed(self.start)

    def range(self):
        return self.start.value() * STEP, max(self.end.value() * STEP, (self.start.value() + 1) * STEP)

    def changed(self, moved):
        if self.start.value() >= self.end.value():
            other = self.end if moved is self.start else self.start
            other.setValue(moved.value() + 1 if moved is self.start else moved.value() - 1)
        start, end = self.range()
        seconds = f"{(end - start) / 1000:.1f}"
        if i18n.current == "pt-BR":
            seconds = seconds.replace(".", ",")
        self.length.setText(tr("Trecho de {seconds} s").format(seconds=seconds))
        self.show_frame(start if moved is self.start else end - 1)

    def show_frame(self, moment):
        frame = self.builder.frame_at(moment)
        if frame is None:
            return
        picture = frame.convert("RGB")
        data = picture.tobytes()
        image = QImage(data, picture.width, picture.height, picture.width * 3, QImage.Format_RGB888)
        self.preview.setPixmap(QPixmap.fromImage(image.copy()).scaled(
            self.preview.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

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
        self.show_frame(self.moment)

    def reject(self):
        if ask(tr("Descartar a gravação?")):
            self.timer.stop()
            super().reject()
