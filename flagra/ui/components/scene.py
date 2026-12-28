from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPen
from PySide6.QtWidgets import QWidget

from flagra.core import resources
from flagra.ui import theme
from flagra.ui.components import motion

KEY, MARK, PRINTS = range(3)
LINE = "#C9C9C9"


class Scene(QWidget):
    def __init__(self, key="PrtSc", kind=KEY, width=290):
        super().__init__()
        self.setFixedWidth(width)
        self.key = key
        self.kind = kind
        self.amount = motion.Transition(self, motion.SLOW)
        self.owl = resources.pixmap("mascot").scaledToWidth(340, Qt.SmoothTransformation)

    def play(self, kind):
        self.kind = kind
        self.amount.value = 0.0
        self.amount.to(1)

    def showEvent(self, event):
        super().showEvent(event)
        self.play(self.kind)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        painter.fillRect(self.rect(), QColor(theme.YELLOW))
        side = 170
        painter.drawPixmap(QRectF((self.width() - side) / 2, self.height() - side + 26, side,
                                  side * self.owl.height() / self.owl.width()),
                           self.owl, QRectF(self.owl.rect()))
        center = QPointF(self.width() / 2, (self.height() - side + 26) / 2 + 8)
        (self._key, self._mark, self._prints)[self.kind](painter, center, self.amount.value)

    def _paper(self, painter, box):
        painter.setPen(QPen(QColor(theme.BLACK), 2.5))
        painter.setBrush(QColor(theme.WHITE))
        painter.drawRoundedRect(box, 12, 12)

    def _rows(self, painter, box, widths, gap):
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(LINE))
        for index, width in enumerate(widths):
            painter.drawRoundedRect(QRectF(box.left() + 18, box.top() + 22 + index * gap,
                                           (box.width() - 36) * width, 10), 5, 5)

    def _key(self, painter, center, amount):
        font = QFont("Consolas")
        font.setPixelSize(30)
        font.setBold(True)
        room = self.width() - 90
        while QFontMetricsF(font).horizontalAdvance(self.key) > room - 30 and font.pixelSize() > 13:
            font.setPixelSize(font.pixelSize() - 1)
        width = max(120, QFontMetricsF(font).horizontalAdvance(self.key) + 44)
        press = 7 * (1 - abs(2 * amount - 1))
        cap = QRectF(center.x() - width / 2, center.y() - 36, width, 66)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#000000"))
        painter.drawRoundedRect(cap.translated(0, 9), 15, 15)
        painter.setBrush(QColor("#262626"))
        painter.drawRoundedRect(cap.translated(0, press), 15, 15)
        painter.setPen(QColor(theme.WHITE))
        painter.setFont(font)
        painter.drawText(cap.translated(0, press), Qt.AlignCenter, self.key)
        full = cap.adjusted(-20, -20, 20, 29)
        frame = QRectF(full.topLeft(), full.size() * amount)
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor(theme.BLACK), 2, Qt.DashLine))
        painter.drawRect(frame)
        painter.setPen(QPen(QColor(theme.BLACK), 2))
        painter.setBrush(QColor(theme.WHITE))
        for x in (frame.left(), frame.center().x(), frame.right()):
            for y in (frame.top(), frame.center().y(), frame.bottom()):
                if QPointF(x, y) != frame.center():
                    painter.drawRect(QRectF(x - 4, y - 4, 8, 8))

    def _mark(self, painter, center, amount):
        box = QRectF(center.x() - 98, center.y() - 72, 196, 144)
        self._paper(painter, box)
        self._rows(painter, box, (0.55, 0.9, 0.7, 0.8), 28)
        painter.setBrush(QColor(theme.BLACK))
        for index, width, start in ((1, 0.9, 0.0), (2, 0.7, 0.35)):
            part = max(0.0, min(1.0, (amount - start) / 0.6))
            painter.drawRoundedRect(QRectF(box.left() + 15, box.top() + 17 + index * 28,
                                           (box.width() - 30) * width * part, 20), 4, 4)
        tip = box.topRight() + QPointF(-84, 28)
        tail = tip + QPointF(74 * amount, -48 * amount)
        painter.setPen(QPen(QColor(theme.RED), 6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawLine(tail, tip)
        if amount > 0.4:
            painter.drawPolyline([tip + QPointF(19, 1), tip, tip + QPointF(8, -17)])

    def _prints(self, painter, center, amount):
        for turn, shift, color in ((-11, -34, "#E8E8E8"), (9, 34, "#F4F4F4"), (0, 0, theme.WHITE)):
            painter.save()
            painter.translate(center.x() + shift * amount, center.y() + abs(shift) * 0.12)
            painter.rotate(turn * amount)
            box = QRectF(-72, -54, 144, 108)
            painter.setPen(QPen(QColor(theme.BLACK), 2.5))
            painter.setBrush(QColor(color))
            painter.drawRoundedRect(box, 12, 12)
            self._rows(painter, box, (0.6, 1, 0.8), 24)
            painter.restore()
