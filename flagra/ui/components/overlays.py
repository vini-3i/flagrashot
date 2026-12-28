from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from flagra.core.i18n import tr
from flagra.ui import theme
from flagra.ui.components import glass, motion
from flagra.ui.components.controls import Button


class Popover(QFrame):
    def __init__(self, parent):
        super().__init__(parent, Qt.Popup | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(8, 8, 8, 8)
        self.body.setSpacing(4)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor("#3A3A3A"), 1))
        painter.setBrush(QColor(theme.SURFACE))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 18, 18)

    def open_at(self, anchor):
        self.adjustSize()
        spot = anchor.mapToGlobal(QPoint(0, anchor.height() + 6))
        area = anchor.screen().availableGeometry()
        spot.setX(max(area.left(), min(spot.x(), area.right() - self.width())))
        if spot.y() + self.height() > area.bottom():
            spot.setY(anchor.mapToGlobal(QPoint(0, 0)).y() - self.height() - 6)
        self.setWindowOpacity(0)
        self.move(spot - QPoint(0, 8))
        self.show()

        def step(value):
            self.setWindowOpacity(value)
            self.move(spot - QPoint(0, round(8 * (1 - value))))

        motion.animate(self, 0.0, 1.0, step, motion.FAST)


class Tooltip(QObject):
    def __init__(self, target, text):
        super().__init__(target)
        self.target = target
        self.text = text
        self.label = None
        self.delay = QTimer(self)
        self.delay.setSingleShot(True)
        self.delay.setInterval(350)
        self.delay.timeout.connect(self.show)
        target.installEventFilter(self)

    def eventFilter(self, _watched, event):
        if event.type() == QEvent.Enter:
            self.delay.start()
        elif event.type() in (QEvent.Leave, QEvent.MouseButtonPress, QEvent.Hide):
            self.hide()
        return False

    def show(self):
        self.hide()
        self.label = QLabel(self.text, self.target, Qt.ToolTip | Qt.FramelessWindowHint)
        self.label.setTextFormat(Qt.PlainText)  # texto de fora nunca vira HTML
        self.label.setStyleSheet(f"background: {theme.RAISED}; color: {theme.TEXT};"
                                 f"border: 1px solid {theme.BORDER};"
                                 "padding: 6px 10px; font-size: 12px;")
        self.label.adjustSize()
        self.label.move(self.target.mapToGlobal(QPoint(0, self.target.height() + 6)))
        self.label.setWindowOpacity(0)
        self.label.show()
        motion.animate(self.label, 0.0, 1.0, self.label.setWindowOpacity, motion.FAST)

    def hide(self):
        self.delay.stop()
        if self.label:
            self.label.hide()
            self.label.deleteLater()
            self.label = None


class Toast(QWidget):
    SECONDS = 4

    def __init__(self, host, text, warning=False, on_click=None):
        super().__init__(host)
        self.color = theme.RED if warning else theme.YELLOW
        self.warning = warning
        self.on_click = on_click
        self.leaving = False
        self.setAttribute(Qt.WA_DeleteOnClose)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(46, 13, 16, 13)
        label = QLabel(text)
        label.setTextFormat(Qt.PlainText)  # um QR Code não pode pôr HTML no aviso
        label.setWordWrap(True)
        label.setStyleSheet(f"color: {theme.TEXT}; background: transparent;")
        layout.addWidget(label)
        self.setFixedWidth(320)
        self.adjustSize()
        QTimer.singleShot(self.SECONDS * 1000, self, self.dismiss)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor("#3A3A3A"), 1))
        painter.setBrush(QColor(theme.RAISED))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 16, 16)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(self.color))
        middle = QPointF(25, self.height() / 2)
        painter.drawEllipse(middle, 11, 11)
        ink = theme.WHITE if self.warning else theme.BLACK
        painter.setPen(QPen(QColor(ink), 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        if self.warning:
            painter.drawLine(middle + QPointF(0, -5), middle + QPointF(0, 1))
            painter.drawPoint(middle + QPointF(0, 5))
        else:
            painter.drawPolyline([middle + QPointF(-4.5, 0.5), middle + QPointF(-1, 4), middle + QPointF(5, -3)])

    def mousePressEvent(self, _event):
        if self.on_click:
            self.on_click()
        self.dismiss()

    def enter(self, y):
        right = self.parentWidget().width() - self.width() - 16
        self.move(self.parentWidget().width(), y)
        self.show()
        self.raise_()
        motion.animate(self, QPoint(self.parentWidget().width(), y), QPoint(right, y), self.move)

    def dismiss(self):
        if self.leaving:
            return
        self.leaving = True
        motion.animate(self, self.pos(), QPoint(self.parentWidget().width(), self.y()),
                       self.move, done=self.close)


def toast(host, text, warning=False, on_click=None, margin=16):
    item = Toast(host, text, warning, on_click)
    bottom = host.height() - margin
    for other in host.findChildren(Toast, options=Qt.FindDirectChildrenOnly):
        if other is not item and other.isVisible() and not other.leaving:
            bottom = min(bottom, other.y() - 8)
    item.enter(bottom - item.height())
    return item


class Modal(QWidget):
    def __init__(self, host, title, text, confirm, on_confirm, danger=False):
        super().__init__(host)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setFocusPolicy(Qt.StrongFocus)
        self.progress = 0.0
        self.closing = False
        self.frost = None
        self.on_confirm = on_confirm
        self.box = QFrame(self)
        self.box.setObjectName("modal")
        self.box.setFixedWidth(400)
        layout = QVBoxLayout(self.box)
        layout.setContentsMargins(26, 24, 26, 22)
        layout.setSpacing(12)
        heading = QLabel(title)
        heading.setObjectName("dialog")
        message = self.message = QLabel(text)
        message.setTextFormat(Qt.PlainText)
        message.setWordWrap(True)
        layout.addWidget(heading)
        layout.addWidget(message)
        layout.addSpacing(8)
        row = QHBoxLayout()
        row.addStretch()
        self.cancel = Button(tr("Cancelar"))
        self.confirm = Button(confirm, "danger" if danger else "primary")
        self.cancel.clicked.connect(self.dismiss)
        self.confirm.clicked.connect(self.accept)
        row.addWidget(self.cancel)
        row.addWidget(self.confirm)
        layout.addLayout(row)
        host.installEventFilter(self)

    def open(self):
        self.frost = glass.frosted(self.parentWidget().grab())
        self.setGeometry(self.parentWidget().rect())
        self.box.adjustSize()
        self.show()
        self.raise_()
        self.setFocus()
        motion.animate(self, 0.0, 1.0, self._step)

    def _step(self, value):
        self.progress = value
        self.box.move((self.width() - self.box.width()) // 2,
                      (self.height() - self.box.height()) // 2 + round(24 * (1 - value)))
        self.update()

    def accept(self):
        if not self.closing:
            self.on_confirm()
            self.dismiss()

    def dismiss(self):
        if not self.closing:
            self.closing = True
            motion.animate(self, self.progress, 0.0, self._step, motion.FAST, self.close)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Resize:
            self.setGeometry(watched.rect())
            self._step(self.progress)
        return False

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setOpacity(self.progress)
        if self.frost:
            painter.drawPixmap(self.rect(), self.frost)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 130))

    def mousePressEvent(self, event):
        if not self.box.geometry().contains(event.position().toPoint()):
            self.dismiss()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.dismiss()
