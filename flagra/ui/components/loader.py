import math

from PySide6.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from flagra.core import resources
from flagra.ui import theme
from flagra.ui.components import motion

TURN_MS = 1300


class Loader(QWidget):
    def __init__(self, side=132):
        super().__init__()
        self.setFixedSize(side, side)
        self.owl = resources.pixmap("mascot").scaledToWidth(round(side * 0.6 * 2), Qt.SmoothTransformation)
        self.owl.setDevicePixelRatio(2)
        self.clock = QElapsedTimer()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)

    def showEvent(self, _event):
        self.clock.start()
        if motion.enabled():
            self.timer.start(16)

    def hideEvent(self, _event):
        self.timer.stop()

    def paintEvent(self, _event):
        turn = (self.clock.elapsed() % TURN_MS) / TURN_MS if self.clock.isValid() else 0
        breath = (1 - math.cos(turn * 2 * math.pi)) / 2
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        size = self.owl.deviceIndependentSize()
        painter.drawPixmap(QPointF((self.width() - size.width()) / 2, (self.height() - size.height()) / 2), self.owl)
        inset = 4 + 9 * breath
        box = QRectF(self.rect()).adjusted(inset, inset, -inset, -inset)
        arm = self.width() * 0.17
        painter.setPen(QPen(QColor(theme.YELLOW), 4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        for corner, x, y in ((box.topLeft(), 1, 1), (box.topRight(), -1, 1),
                             (box.bottomLeft(), 1, -1), (box.bottomRight(), -1, -1)):
            painter.drawPolyline([corner + QPointF(arm * x, 0), corner, corner + QPointF(0, arm * y)])


class LoadingPage(QWidget):
    def __init__(self, text):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setSpacing(18)
        layout.addStretch()
        layout.addWidget(Loader(), alignment=Qt.AlignHCenter)
        self.label = QLabel(text)
        self.label.setStyleSheet(f"color: {theme.TEXT}; font-size: 15px; font-weight: 700;")
        layout.addWidget(self.label, alignment=Qt.AlignHCenter)
        layout.addStretch()


class Intro(QWidget):
    HOLD_MS = 650

    def __init__(self, host, text):
        super().__init__(host)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(LoadingPage(text))
        self.picture = None
        self.opacity = 1.0
        self.setGeometry(host.rect())
        self.show()
        self.raise_()
        QTimer.singleShot(self.HOLD_MS if motion.enabled() else 0, self, self.leave)

    def leave(self):
        self.picture = self.grab()
        for child in self.findChildren(QWidget, options=Qt.FindDirectChildrenOnly):
            child.hide()
        motion.animate(self, 1.0, 0.0, self._step, done=self.deleteLater)

    def _step(self, value):
        self.opacity = value
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        if self.picture:
            painter.setOpacity(self.opacity)
            painter.drawPixmap(0, 0, self.picture)
        else:
            painter.fillRect(self.rect(), QColor(theme.BACKGROUND))
