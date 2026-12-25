from PySide6.QtCore import QPointF, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (QColor, QFont, QGuiApplication, QPainter, QPainterPath, QPen,
                           QRegion)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QWidget

from flagra.core import resources
from flagra.core.i18n import tr
from flagra.ui import theme
from flagra.ui.components import motion

NAME, HANDLE, ROLE = "KOOPER", "@xkvini", "DESENVOLVEDOR"
DISCORD = "#5865F2"
TILE = 48
LAYERS = 4


class AboutMe(QWidget):
    copied = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(QSize(210, 200))
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.TabFocus)
        self.open = False
        self.icon = QSvgRenderer(str(resources.ASSETS / "discord.svg"), self)
        self.photo = resources.pixmap("avatar")
        self.progress = motion.Transition(self, duration=220)
        self.progress.animation.finished.connect(self._trim)
        self._trim()

    def tile_area(self):
        return QRect(self.width() - 74, self.height() - 78, 74, 78)

    def _trim(self):
        if self.open:
            self.clearMask()
        elif not self.progress.value:
            self.setMask(QRegion(self.tile_area()))

    def set_open(self, value):
        if value != self.open:
            self.open = value
            self._trim()
            self.progress.to(1 if value else 0)

    def mouseMoveEvent(self, event):
        over = self.tile_area().contains(event.position().toPoint())
        self.setCursor(Qt.PointingHandCursor if over else Qt.ArrowCursor)
        if over:
            self.set_open(True)

    def leaveEvent(self, _event):
        self.set_open(False)

    def focusInEvent(self, _event):
        self.set_open(True)

    def focusOutEvent(self, _event):
        self.set_open(False)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.copy_handle()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.copy_handle()
        else:
            super().keyPressEvent(event)

    def copy_handle(self):
        QGuiApplication.clipboard().setText(HANDLE)
        self.copied.emit(HANDLE)


    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        amount = self.progress.value
        center = QPointF(self.width() - 38, self.height() - 40)
        if amount:
            self._paint_card(painter, amount, center.x())
        for level in range(LAYERS, -1, -1):
            if level and not amount:
                continue
            painter.save()
            painter.translate(center + QPointF(0, level * 4.5 * amount - 6 * amount))
            painter.scale(1, 1 - 0.42 * amount)
            painter.rotate(45 * amount)
            if level:
                painter.setOpacity(amount * (1 - level / (LAYERS + 1)))
                painter.setPen(QPen(QColor(DISCORD), 1.4))
                painter.setBrush(QColor(theme.BACKGROUND))
                painter.drawRoundedRect(QRectF(-TILE / 2, -TILE / 2, TILE, TILE), 13, 13)
            else:
                self.icon.render(painter, QRectF(-TILE / 2, -TILE / 2, TILE, TILE))
            painter.restore()

    def _font(self, pixels, weight=QFont.Normal):
        font = QFont(self.font())
        font.setPixelSize(pixels)
        font.setWeight(weight)
        return font

    def _paint_card(self, painter, amount, pointer_x):
        painter.save()
        painter.setOpacity(amount)
        painter.translate(0, 10 * (1 - amount))
        box = QRectF(1, 8, self.width() - 2, 100)
        shape = QPainterPath()
        shape.addRoundedRect(box, 14, 14)
        pointer = QPainterPath()
        pointer.moveTo(pointer_x - 9, box.bottom() - 1)
        pointer.lineTo(pointer_x, box.bottom() + 9)
        pointer.lineTo(pointer_x + 9, box.bottom() - 1)
        pointer.closeSubpath()
        painter.setPen(QPen(QColor(theme.BORDER), 1))
        painter.setBrush(QColor(theme.SURFACE))
        painter.drawPath(shape.united(pointer))

        avatar = QRectF(box.left() + 14, box.top() + 14, 44, 44)
        frame = QPainterPath()
        frame.addRoundedRect(avatar, 11, 11)
        painter.save()
        painter.setClipPath(frame)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        painter.drawPixmap(avatar, self.photo, QRectF(self.photo.rect()))
        painter.restore()

        left = avatar.right() + 12
        painter.setPen(QColor(theme.TEXT))
        painter.setFont(self._font(14, QFont.Bold))
        painter.drawText(QPointF(left, avatar.top() + 18), NAME)
        painter.setPen(QColor(DISCORD).lighter(125))
        painter.setFont(self._font(13))
        painter.drawText(QPointF(left, avatar.top() + 38), HANDLE)
        painter.setPen(QColor(theme.MUTED))
        role = self._font(10, QFont.DemiBold)
        role.setLetterSpacing(QFont.AbsoluteSpacing, 1.4)
        painter.setFont(role)
        painter.drawText(QPointF(avatar.left(), box.bottom() - 14), tr(ROLE))
        painter.restore()
