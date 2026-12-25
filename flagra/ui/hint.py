from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from flagra.ui.theme import BORDER, MUTED, SURFACE, YELLOW

ARROW = 7
GAP = 4
DELAY_MS = 120


class Hint(QWidget):
    def __init__(self, host):
        super().__init__(host)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.texts = {}
        self.target = None
        self.above = False
        self.arrow_x = 0
        self.column = QVBoxLayout(self)
        self.column.setSpacing(2)
        self.title = QLabel()
        self.title.setStyleSheet(f"color: {YELLOW}; font-weight: 800; font-size: 13px;")
        self.detail = QLabel()
        self.detail.setStyleSheet(f"color: {MUTED}; font-size: 12px;")
        for label in (self.title, self.detail):
            label.setAlignment(Qt.AlignCenter)
            self.column.addWidget(label)
        self.delay = QTimer(self)
        self.delay.setSingleShot(True)
        self.delay.setInterval(DELAY_MS)
        self.delay.timeout.connect(self.reveal)
        self.hide()

    def attach(self, button, title, detail=""):
        if button not in self.texts:
            button.installEventFilter(self)
        self.texts[button] = (title, detail)
        button.setAccessibleName(title)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Enter:
            self.dismiss()
            self.target = watched
            self.delay.start()
        elif event.type() in (QEvent.Leave, QEvent.MouseButtonPress, QEvent.Hide):
            self.dismiss()
        return False

    def dismiss(self):
        self.delay.stop()
        self.hide()

    def reveal(self):
        if self.target is None or not self.target.isVisible():
            return
        title, detail = self.texts[self.target]
        self.title.setText(title)
        self.detail.setText(detail)
        self.detail.setVisible(bool(detail))
        host = self.parentWidget()
        corner = self.target.mapTo(host, QPoint(0, 0))
        self._margins(above=False)
        below = corner.y() + self.target.height() + GAP
        bar_bottom = corner.y() - self.target.y() + self.target.parentWidget().height()
        if max(below, bar_bottom) + self.height() > host.height():
            self._margins(above=True)
            y = corner.y() - GAP - self.height()
        else:
            y = below
        center = corner.x() + self.target.width() // 2
        x = max(4, min(center - self.width() // 2, host.width() - self.width() - 4))
        self.arrow_x = center - x
        self.move(x, y)
        self.show()
        self.raise_()

    def _margins(self, above):
        self.above = above
        self.column.setContentsMargins(12, 7 + (0 if above else ARROW), 12, 7 + (ARROW if above else 0))
        self.column.activate()
        self.resize(self.column.sizeHint())

    def paintEvent(self, _event):
        box = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        if self.above:
            box.setBottom(box.bottom() - ARROW)
            base, tip = box.bottom() - 1, box.bottom() + ARROW
        else:
            box.setTop(box.top() + ARROW)
            base, tip = box.top() + 1, box.top() - ARROW
        bubble = QPainterPath()
        bubble.addRoundedRect(box, 8, 8)
        arrow = QPainterPath()
        x = self.arrow_x
        arrow.addPolygon(QPolygonF([QPointF(x - ARROW, base), QPointF(x, tip), QPointF(x + ARROW, base)]))
        arrow.closeSubpath()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor(BORDER), 1))
        painter.setBrush(QColor(SURFACE))
        painter.drawPath(bubble.united(arrow))
