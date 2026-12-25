from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QStackedWidget, QVBoxLayout, QWidget

from flagra import APP_NAME
from flagra.core import resources
from flagra.core.i18n import tr
from flagra.ui import theme
from flagra.ui.components.controls import Button

PAGES = (
    ("Aperte {hotkey} para capturar",
     "Arraste a área que você quer, ou clique numa janela. Ctrl+C copia e Esc sai."),
    ("Marque antes de mandar",
     "Na barra embaixo do recorte há setas, texto, tarja e borrão para esconder o que for particular."),
    ("Seus prints ficam guardados",
     "Clique no ícone perto do relógio para capturar, ou abra o painel para ver, arrastar e juntar prints."),
)


LOADING_MS = 1200


class Spinner(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(44, 44)
        self.angle = 0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.turn)

    def turn(self):
        self.angle = (self.angle + 8) % 360
        self.update()

    def showEvent(self, _event):
        self.timer.start(16)

    def hideEvent(self, _event):
        self.timer.stop()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        box = QRectF(self.rect()).adjusted(4, 4, -4, -4)
        painter.setPen(QPen(QColor(theme.BORDER), 4))
        painter.drawEllipse(box)
        painter.setPen(QPen(QColor(theme.YELLOW), 4, Qt.SolidLine, Qt.RoundCap))
        painter.drawArc(box, -self.angle * 16, 100 * 16)


class Welcome(QDialog):
    def __init__(self, app):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setFixedSize(440, 420)
        hotkey = app.tray.hotkey_name or app.config.get("atalho")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(16)
        mascot = QLabel()
        mascot.setPixmap(resources.pixmap("mascot").scaledToWidth(120, Qt.SmoothTransformation))
        mascot.setAlignment(Qt.AlignCenter)
        layout.addWidget(mascot)
        self.pages = QStackedWidget()
        for title, text in PAGES:
            page = QWidget()
            column = QVBoxLayout(page)
            column.setContentsMargins(0, 0, 0, 0)
            column.setSpacing(10)
            for content, name in ((tr(title).format(hotkey=hotkey), "title"), (tr(text), "muted")):
                line = QLabel(content)
                line.setObjectName(name)
                if name == "title":
                    line.setStyleSheet("font-size: 20px; font-weight: 800;")
                line.setWordWrap(True)
                line.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
                column.addWidget(line)
            column.addStretch()
            self.pages.addWidget(page)
        layout.addWidget(self.pages, 1)
        self.loading = QWidget()
        wait = QVBoxLayout(self.loading)
        wait.addWidget(Spinner(), alignment=Qt.AlignHCenter)
        text = QLabel(tr("Abrindo o painel"))
        text.setObjectName("muted")
        wait.addWidget(text, alignment=Qt.AlignHCenter)
        wait.addStretch()
        layout.addWidget(self.loading, 1)
        self.loading.hide()
        self.dots = QLabel()
        self.dots.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.dots)
        row = QHBoxLayout()
        self.back = Button(tr("Voltar"), "ghost")
        self.back.clicked.connect(lambda: self.go(self.pages.currentIndex() - 1))
        self.next = Button("", "primary")
        self.next.clicked.connect(self.advance)
        row.addWidget(self.back)
        row.addStretch()
        row.addWidget(self.next)
        layout.addLayout(row)
        self.go(0)

    def go(self, index):
        self.pages.setCurrentIndex(index)
        last = index == len(PAGES) - 1
        self.back.setVisible(index > 0)
        self.next.setText(tr("Começar") if last else tr("Próximo"))
        self.next.updateGeometry()
        self.dots.setText(" ".join(
            f'<span style="color:{theme.YELLOW if dot == index else theme.BORDER}">●</span>'
            for dot in range(len(PAGES))))

    def load(self):
        for widget in (self.pages, self.dots, self.back, self.next):
            widget.hide()
        self.loading.show()
        QTimer.singleShot(LOADING_MS, self, self.finish)

    def finish(self):
        if self.isVisible():
            self.accept()

    def advance(self):
        if self.pages.currentIndex() == len(PAGES) - 1:
            self.load()
        else:
            self.go(self.pages.currentIndex() + 1)
