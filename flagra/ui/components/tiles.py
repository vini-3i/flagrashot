from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath
from PySide6.QtWidgets import QAbstractButton, QSizePolicy

from flagra.core import resources
from flagra.ui import theme
from flagra.ui.components import glass, motion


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
        amount = 1.0 if self.hasFocus() else self.hover.value
        color = QColor(theme.YELLOW)
        color.setAlpha(round(28 + 200 * amount))
        return color if amount else None


class ActionTile(_Tile):
    def __init__(self, title, detail, icon="", glyph=""):
        super().__init__(78)
        self.setText(title)
        self.setAccessibleDescription(detail)
        self.detail = detail
        self.glyph = glyph
        self.picture = QIcon(str(resources.ASSETS / "tools" / f"{icon}.png")) if icon else None

    def paintEvent(self, _event):
        painter = QPainter(self)
        glass.paint(self, painter, 18, self.border())
        badge = QRectF(14, (self.height() - 38) / 2, 38, 38)
        fill = QColor(theme.YELLOW)
        fill.setAlpha(round(30 + 225 * self.hover.value))
        painter.setPen(Qt.NoPen)
        painter.setBrush(fill)
        painter.drawRoundedRect(badge, 12, 12)
        ink = QColor(theme.BLACK if self.hover.value > 0.5 else theme.YELLOW)
        if self.picture:
            picture = self.picture.pixmap(QSize(18, 18), self.devicePixelRatioF())
            tint = QPainter(picture)
            tint.setCompositionMode(QPainter.CompositionMode_SourceIn)
            tint.fillRect(picture.rect(), ink)
            tint.end()
            painter.drawPixmap(int(badge.center().x() - 9), int(badge.center().y() - 9), picture)
        font = QFont(painter.font())
        font.setPixelSize(14)
        font.setWeight(QFont.Bold)
        painter.setFont(font)
        painter.setPen(ink)
        if self.glyph:
            painter.drawText(badge, Qt.AlignCenter, self.glyph)
        text = QRectF(64, 0, self.width() - 72, self.height())
        painter.setPen(QColor(theme.TEXT))
        painter.drawText(text.adjusted(0, 0, 0, -self.height() / 2 + 1), Qt.AlignLeft | Qt.AlignBottom,
                         painter.fontMetrics().elidedText(self.text(), Qt.ElideRight, int(text.width())))
        font.setPixelSize(12)
        font.setWeight(QFont.Normal)
        painter.setFont(font)
        painter.setPen(QColor(theme.MUTED))
        painter.drawText(text.adjusted(0, self.height() / 2 + 3, 0, 0), Qt.AlignLeft | Qt.AlignTop,
                         painter.fontMetrics().elidedText(self.detail, Qt.ElideRight, int(text.width())))


class ShotTile(_Tile):
    def __init__(self, path, picture, action):
        super().__init__(104)
        self.path = path
        self.picture = picture
        self.action = action
        self.setAccessibleName(f"{action}: {path.name}")

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        glass.paint(self, painter, 16, self.border())
        room = QRectF(self.rect()).adjusted(7, 7, -7, -7)
        clip = QPainterPath()
        clip.addRoundedRect(room, 10, 10)
        painter.setClipPath(clip)
        if not self.picture.isNull():
            size = self.picture.size().scaled(room.size().toSize(), Qt.KeepAspectRatio)
            spot = QRectF(room.center().x() - size.width() / 2, room.center().y() - size.height() / 2,
                          size.width(), size.height())
            painter.drawPixmap(spot, self.picture, QRectF(self.picture.rect()))
        if self.hover.value or self.hasFocus():
            amount = max(self.hover.value, float(self.hasFocus()))
            painter.fillRect(room, QColor(0, 0, 0, round(170 * amount)))
            font = QFont(painter.font())
            font.setWeight(QFont.Bold)
            painter.setFont(font)
            painter.setOpacity(amount)
            painter.setPen(QColor(theme.YELLOW))
            painter.drawText(room, Qt.AlignCenter, self.action)
