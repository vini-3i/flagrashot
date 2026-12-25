from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QFrame, QLabel, QVBoxLayout, QWidget

from flagra.core import badges
from flagra.core.i18n import tr
from flagra.ui import theme
from flagra.ui.components import glass, motion

CLEAR = "#00FFFFFF"
LIP = 3
LIPS = {"primary": "#8F7700", "danger": "#7A0300"}


def mix(first, second, amount):
    a, b = QColor(first), QColor(second)
    return QColor(*(round(x + (y - x) * amount) for x, y in zip(a.getRgb(), b.getRgb())))


class Button(QAbstractButton):
    STYLES = {
        "plain": ("#14FFFFFF", "#28FFFFFF", theme.TEXT, theme.TEXT, "#22FFFFFF"),
        "primary": (theme.YELLOW, theme.YELLOW_HOVER, theme.BLACK, theme.BLACK, None),
        "danger": (theme.RED, "#FF1F18", "#FFFFFF", "#FFFFFF", None),
        "ghost": (CLEAR, "#14FFFFFF", theme.MUTED, theme.TEXT, None),
        "nav": (CLEAR, "#0CFFFFFF", theme.MUTED, theme.TEXT, None),
        "selected": ("#1CFFFFFF", "#1CFFFFFF", theme.TEXT, theme.TEXT, "#30FFFFFF"),
        "current": (CLEAR, CLEAR, theme.BLACK, theme.BLACK, None),
    }

    def __init__(self, text="", style="plain", align=Qt.AlignCenter):
        super().__init__()
        self.setText(text)
        self.style_name = style
        self.align = align
        self.hover = motion.Transition(self)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)

    def set_style(self, style):
        self.style_name = style
        self.update()

    def sizeHint(self):
        icon = 26 if not self.icon().isNull() else 0
        lip = LIP if self.style_name in LIPS else 0
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) + 34 + icon, 36 + lip)

    def minimumSizeHint(self):
        return self.sizeHint()

    def enterEvent(self, _event):
        self.hover.to(1)

    def leaveEvent(self, _event):
        self.hover.to(0)

    def paintEvent(self, _event):
        base, over, ink, ink_over, border = self.STYLES[self.style_name]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        box = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        lip = LIPS.get(self.style_name)
        if lip:
            box.setBottom(box.bottom() - LIP)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(lip))
            painter.drawRoundedRect(box.translated(0, LIP), box.height() / 2, box.height() / 2)
            if self.isDown():
                box.translate(0, LIP - 1)
        painter.setPen(QPen(QColor("#FFFFFF" if lip else theme.YELLOW), 1.5) if self.hasFocus()
                       else QPen(QColor(border), 1) if border else Qt.NoPen)
        painter.setBrush(mix(base, over, self.hover.value))
        radius = min(box.height() / 2, 18)
        painter.drawRoundedRect(box, radius, radius)
        inner = box.adjusted(15, 0, -15, 0)
        if not self.icon().isNull():
            current = self.style_name == "current"
            picture = self.icon().pixmap(QSize(18, 18), self.devicePixelRatioF())
            if current:
                tint = QPainter(picture)
                tint.setCompositionMode(QPainter.CompositionMode_SourceIn)
                tint.fillRect(picture.rect(), QColor(theme.BLACK))
                tint.end()
            painter.setOpacity(1 if current else 0.6 + 0.4 * self.hover.value)
            painter.drawPixmap(int(inner.left()), int(inner.center().y() - 9), picture)
            painter.setOpacity(1)
            inner.setLeft(inner.left() + 26)
        font = QFont(painter.font())
        font.setWeight(QFont.Bold if self.style_name in ("primary", "danger", "current")
                       else QFont.DemiBold)
        painter.setFont(font)
        painter.setPen(mix(ink, ink_over, self.hover.value))
        painter.drawText(inner, self.align | Qt.AlignVCenter, self.text())


class DownloadButton(QAbstractButton):
    def __init__(self):
        super().__init__()
        self.setFixedSize(28, 28)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)
        self.hover = motion.Transition(self)

    def enterEvent(self, _event):
        self.hover.to(1)

    def leaveEvent(self, _event):
        self.hover.to(0)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor(theme.YELLOW), 1.5) if self.hasFocus() else Qt.NoPen)
        painter.setBrush(mix(theme.RED, "#FF1F18", self.hover.value))
        painter.drawEllipse(QRectF(1, 1, 26, 26))
        painter.setPen(QPen(QColor("#FFFFFF"), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawLine(QPointF(14, 8), QPointF(14, 16.5))
        painter.drawPolyline([QPointF(10, 13), QPointF(14, 17), QPointF(18, 13)])
        painter.drawLine(QPointF(9.5, 20.5), QPointF(18.5, 20.5))


class Switch(QAbstractButton):
    def __init__(self, checked=False):
        super().__init__()
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.position = motion.Transition(self)
        self.setChecked(checked)
        self.position.value = float(checked)
        self.toggled.connect(self.position.to)

    def sizeHint(self):
        return QSize(40, 22)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        value = self.position.value
        painter.setPen(QPen(QColor(theme.YELLOW), 1.5) if self.hasFocus() else Qt.NoPen)
        painter.setBrush(mix("#3A3A3A", theme.YELLOW, value))
        painter.drawRoundedRect(QRectF(1, 1, 38, 20), 10, 10)
        painter.setPen(Qt.NoPen)
        painter.setBrush(mix("#BDBDBD", theme.BLACK, value))
        painter.drawEllipse(QPointF(11 + 18 * value, 11), 7, 7)


class Card(QFrame):
    def __init__(self, hover_border=False):
        super().__init__()
        self.hover_border = hover_border
        self.hover = motion.Transition(self)
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(18, 16, 18, 16)
        self.body.setSpacing(8)

    def enterEvent(self, _event):
        if self.hover_border:
            self.hover.to(1)

    def leaveEvent(self, _event):
        if self.hover_border:
            self.hover.to(0)

    def paintEvent(self, _event):
        glass.paint(self, QPainter(self), 22, mix("#1CFFFFFF", theme.YELLOW, self.hover.value))


class SelectionFrame(QWidget):
    PAD = 12
    LABEL = 20

    def __init__(self, content):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(self.PAD, self.PAD, self.PAD, self.PAD + self.LABEL)
        layout.addWidget(content)
        self.content = content
        self.reach = motion.Transition(self, duration=600)
        self.reach.value = 1.0

    def drag(self):
        self.reach.value = 0.0
        self.reach.to(1)

    def showEvent(self, event):
        super().showEvent(event)
        self.drag()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        full = QRectF(self.rect()).adjusted(5, 5, -5, -self.LABEL - 3)
        amount = self.reach.value
        box = QRectF(full.left(), full.top(), full.width() * amount, full.height() * amount)
        painter.setPen(QPen(QColor(theme.YELLOW), 1.5, Qt.DashLine))
        painter.drawRect(box)
        painter.setPen(QPen(QColor(theme.YELLOW), 1.5))
        painter.setBrush(QColor("#FFFFFF"))
        for x in (box.left(), box.center().x(), box.right()):
            for y in (box.top(), box.center().y(), box.bottom()):
                if (x, y) != (box.center().x(), box.center().y()):
                    painter.drawRect(QRectF(x - 3.5, y - 3.5, 7, 7))
        font = QFont("Consolas")
        font.setPixelSize(11)
        font.setBold(True)
        painter.setFont(font)
        text = f"{round(box.width())} × {round(box.height())}"
        width = painter.fontMetrics().horizontalAdvance(text) + 12
        tag = QRectF(max(box.left(), box.right() - width), box.bottom() + 7, width, 16)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#000000"))
        painter.drawRoundedRect(tag, 4, 4)
        painter.setPen(QColor("#FFFFFF"))
        painter.drawText(tag, Qt.AlignCenter, text)


BADGE_COLORS = {
    "NOVO": (theme.YELLOW, theme.BLACK),
    "ATUALIZADO": (theme.WHITE, theme.BLACK),
    "BETA": (theme.RED, theme.WHITE),
}


class Badge(QLabel):
    def __init__(self, text, color=theme.RED, ink=theme.WHITE):
        super().__init__(text)
        self.setFixedHeight(18)
        self.setStyleSheet(f"background: {color}; color: {ink}; border-radius: 9px;"
                           "padding: 0px 9px; font-weight: 800; font-size: 10px;")

    @classmethod
    def of(cls, kind):
        badge = cls(tr(kind), *BADGE_COLORS[kind])
        badge.setToolTip(tr(badges.MEANING[kind]))
        return badge


class Dropdown(Button):
    changed = Signal(str)

    def __init__(self, options, current, label=str):
        super().__init__(align=Qt.AlignLeft)
        self.label = label
        self.options = list(options)
        self.popover = None
        self.set_value(current)
        self.clicked.connect(self.open)

    def set_value(self, value):
        self.value = value
        self.setText(self.label(value))
        self.updateGeometry()

    def sizeHint(self):
        return QSize(170, 36)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor(theme.MUTED), 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        x, y = self.width() - 20, self.height() / 2 - 1.5
        painter.drawPolyline([QPointF(x - 4, y), QPointF(x, y + 4), QPointF(x + 4, y)])

    def open(self):
        from flagra.ui.components.overlays import Popover
        self.popover = Popover(self)
        for option in self.options:
            item = Button(self.label(option), "selected" if option == self.value else "ghost", Qt.AlignLeft)
            item.setMinimumWidth(self.width() - 16)
            item.clicked.connect(lambda _=False, v=option: self.choose(v))
            self.popover.body.addWidget(item)
        self.popover.open_at(self)

    def choose(self, value):
        if self.popover:
            self.popover.close()
            self.popover = None
        if value != self.value:
            self.set_value(value)
            self.changed.emit(value)
