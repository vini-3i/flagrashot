from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QStackedWidget, QVBoxLayout, QWidget

from flagra import APP_NAME
from flagra.core.i18n import tr
from flagra.ui import theme
from flagra.ui.components import motion
from flagra.ui.components.controls import Button, mix
from flagra.ui.components.loader import LoadingPage
from flagra.ui.components.scene import Scene

PAGES = (
    ("Aperte {hotkey} para capturar",
     "Arraste a área que você quer, ou clique numa janela. Ctrl+C copia e Esc sai."),
    ("Marque antes de mandar",
     "Na barra embaixo do recorte há setas, texto, tarja e borrão para esconder o que for particular."),
    ("Seus prints ficam guardados",
     "Clique no ícone perto do relógio para capturar, ou abra o painel para ver, arrastar e juntar prints."),
)

LOADING_MS = 900


class Steps(QWidget):
    def __init__(self, count):
        super().__init__()
        self.count = count
        self.setFixedSize(count * 34, 6)
        self.place = motion.Transition(self, motion.NORMAL)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        for index in range(self.count):
            painter.setBrush(mix(theme.HOVER, theme.YELLOW, max(0.0, min(1.0, self.place.value - index + 1))))
            painter.drawRoundedRect(QRectF(index * 34, 0, 28, 6), 3, 3)


class Welcome(QDialog):
    def __init__(self, app):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setFixedSize(720, 420)
        hotkey = app.tray.hotkey_name or app.config.get("atalho")
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.scene = Scene(hotkey)
        outer.addWidget(self.scene)
        self.content = QWidget()
        outer.addWidget(self.content, 1)
        layout = QVBoxLayout(self.content)
        layout.setContentsMargins(40, 44, 36, 30)
        self.steps = Steps(len(PAGES))
        layout.addWidget(self.steps)
        layout.addSpacing(26)
        self.pages = QStackedWidget()
        for title, text in PAGES:
            page = QWidget()
            column = QVBoxLayout(page)
            column.setContentsMargins(0, 0, 0, 0)
            column.setSpacing(14)
            for content, style in ((tr(title).format(hotkey=hotkey), "font-size: 28px; font-weight: 800;"),
                                   (tr(text), f"font-size: 15px; color: {theme.MUTED};")):
                line = QLabel(content)
                line.setStyleSheet(style)
                line.setWordWrap(True)
                line.setAlignment(Qt.AlignLeft | Qt.AlignTop)
                column.addWidget(line)
            column.addStretch()
            self.pages.addWidget(page)
        layout.addWidget(self.pages, 1)
        row = QHBoxLayout()
        self.back = Button(tr("Voltar"), "ghost")
        self.back.clicked.connect(lambda: self.go(self.pages.currentIndex() - 1))
        self.next = Button("", "primary")
        self.next.clicked.connect(self.advance)
        row.addWidget(self.back)
        row.addStretch()
        row.addWidget(self.next)
        layout.addLayout(row)
        self.loading = LoadingPage(tr("Abrindo o painel"))
        outer.addWidget(self.loading, 1)
        self.loading.hide()
        self.go(0)

    def go(self, index):
        self.pages.setCurrentIndex(index)
        self.scene.play(index)
        self.steps.place.to(index)
        self.back.setVisible(index > 0)
        self.next.setText(tr("Começar") if index == len(PAGES) - 1 else tr("Próximo"))
        self.next.updateGeometry()
        self.next.setFocus()

    def load(self):
        self.scene.hide()
        self.content.hide()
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
