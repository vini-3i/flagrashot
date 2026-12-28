from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QVBoxLayout

from flagra import APP_NAME
from flagra.core import resources
from flagra.core.i18n import tr
from flagra.ui.components import motion
from flagra.ui.components.controls import Button


class Message(QDialog):
    def __init__(self, text, refuse=None, confirm=None):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setWindowFlag(Qt.WindowStaysOnTopHint)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 22)
        layout.setSpacing(22)
        top = QHBoxLayout()
        top.setSpacing(20)
        owl = QLabel()
        picture = resources.pixmap("mascot").scaledToWidth(144, Qt.SmoothTransformation)
        picture.setDevicePixelRatio(2)
        owl.setPixmap(picture)
        top.addWidget(owl, alignment=Qt.AlignTop)
        label = QLabel(text)
        label.setTextFormat(Qt.PlainText)
        label.setWordWrap(True)
        label.setFixedWidth(330)
        label.setStyleSheet("font-size: 14px;")
        top.addWidget(label, 1)
        layout.addLayout(top)
        row = QHBoxLayout()
        row.addStretch()
        if refuse:
            no = Button(refuse)
            no.clicked.connect(self.reject)
            row.addWidget(no)
            no.setFocus()
        if confirm:
            yes = Button(confirm, "primary")
            yes.clicked.connect(self.accept)
            row.addWidget(yes)
            if not refuse:
                yes.setFocus()
        layout.addLayout(row)
        layout.setSizeConstraint(QVBoxLayout.SetFixedSize)
        self.setWindowOpacity(0)
        motion.animate(self, 0.0, 1.0, self.setWindowOpacity)


def ask(text):
    return Message(text, tr("Não"), tr("Sim")).exec() == QDialog.Accepted


def tell(text):
    Message(text, confirm=tr("Entendi")).exec()
