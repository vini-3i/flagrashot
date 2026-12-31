from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter
from PySide6.QtWidgets import QAbstractButton, QSizePolicy

from flagra.core import resources
from flagra.services import storage
from flagra.ui import theme
from flagra.ui.components import glass, motion
from flagra.ui.components.controls import mix
from flagra.ui.components.pictures import cover, paint_cover, paint_tag


class _Tile(QAbstractButton):
    def __init__(self, height):
        super().__init__()
        self.hover = motion.Transition(self)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)
        self.setFixedHeight(height)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def enterEvent(self, _event):
        self.hover.to(1)

    def leaveEvent(self, _event):
        self.hover.to(0)

    def sizeHint(self):
        return QSize(150, self.height())

    def minimumSizeHint(self):
        return QSize(120, self.height())

    def border(self):
        return QColor(theme.YELLOW) if self.hasFocus() else mix(theme.BORDER, theme.YELLOW, self.hover.value)


class ActionTile(_Tile):
    def __init__(self, title, detail, icon):
        super().__init__(112)
        self.setText(title)
        self.setAccessibleDescription(detail)
        self.detail = detail
        self.picture = QIcon(str(resources.ASSETS / "tools" / f"{icon}.png"))

    def paintEvent(self, _event):
        painter = QPainter(self)
        glass.paint(self, painter, 18, self.border(), mix(theme.SURFACE, theme.RAISED, self.hover.value))
        badge = QRectF(16, 15, 36, 36)
        painter.setPen(Qt.NoPen)
        painter.setBrush(mix("#332C08", theme.YELLOW, self.hover.value))
        painter.drawRoundedRect(badge, 11, 11)
        picture = self.picture.pixmap(QSize(18, 18), self.devicePixelRatioF())
        tint = QPainter(picture)
        tint.setCompositionMode(QPainter.CompositionMode_SourceIn)
        tint.fillRect(picture.rect(), mix(theme.YELLOW, theme.BLACK, self.hover.value))
        tint.end()
        painter.drawPixmap(int(badge.center().x() - 9), int(badge.center().y() - 9), picture)
        font = QFont(painter.font())
        for top, pixels, weight, color, text in ((60, 14, QFont.Bold, theme.TEXT, self.text()),
                                                 (80, 12, QFont.Normal, theme.MUTED, self.detail)):
            font.setPixelSize(pixels)
            font.setWeight(weight)
            painter.setFont(font)
            painter.setPen(QColor(color))
            room = QRectF(16, top, self.width() - 26, 20)
            painter.drawText(room, Qt.AlignLeft | Qt.AlignVCenter,
                             painter.fontMetrics().elidedText(text, Qt.ElideRight, int(room.width())))


class ShotTile(_Tile):
    def __init__(self, path, action):
        super().__init__(112)
        self.path = path
        self.picture = cover(path, QSize(220, 112))
        self.action = action
        self.setAccessibleName(f"{action}: {path.name}")

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        box = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        paint_cover(painter, box, self.picture, 14)
        if storage.is_gif(self.path):
            paint_tag(painter, box, "GIF")
        amount = max(self.hover.value, float(self.hasFocus()))
        painter.setPen(self.border())
        painter.setBrush(QColor(0, 0, 0, round(165 * amount)))
        painter.drawRoundedRect(box, 14, 14)
        if amount:
            font = QFont(painter.font())
            font.setWeight(QFont.Bold)
            painter.setFont(font)
            painter.setOpacity(amount)
            painter.setPen(QColor(theme.YELLOW))
            painter.drawText(box, Qt.AlignCenter, self.action)
