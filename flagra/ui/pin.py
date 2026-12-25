from PySide6.QtCore import QPoint, QSize, Qt
from PySide6.QtGui import QColor, QGuiApplication, QKeySequence, QPainter, QPen, QShortcut
from PySide6.QtWidgets import QWidget

from flagra.core.i18n import tr
from flagra.ui.theme import ACCENT


class PinWindow(QWidget):
    def __init__(self, image, position):
        super().__init__()
        self.image = image
        self.base = image.deviceIndependentSize().toSize()
        self.zoom = 1.0
        self.grab_point = QPoint()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setCursor(Qt.SizeAllCursor)
        self.setToolTip(tr("Arraste para mover. A rodinha muda o tamanho. Esc ou botão direito fecha."))
        self.resize(self.base)
        self.move(position)
        QShortcut(QKeySequence("Esc"), self, activated=self.close)
        QShortcut(QKeySequence("Ctrl+C"), self, activated=self.copy)

    def copy(self):
        QGuiApplication.clipboard().setPixmap(self.image)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        painter.drawPixmap(self.rect(), self.image)
        painter.setPen(QPen(QColor(ACCENT), 2))
        painter.drawRect(self.rect().adjusted(1, 1, -1, -1))

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            self.close()
        elif event.button() == Qt.LeftButton:
            self.grab_point = event.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self.grab_point)

    def mouseDoubleClickEvent(self, _event):
        self.close()

    def wheelEvent(self, event):
        step = 0.1 if event.angleDelta().y() > 0 else -0.1
        self.zoom = max(0.3, min(3.0, self.zoom + step))
        self.resize(QSize(round(self.base.width() * self.zoom),
                          round(self.base.height() * self.zoom)))
