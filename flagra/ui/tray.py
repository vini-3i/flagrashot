from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from flagra import APP_NAME, VERSION
from flagra.core import resources
from flagra.core.i18n import tr
from flagra.services import notifications
from flagra.ui import theme


def with_badge(icon):
    pixmap = icon.pixmap(256, 256)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor(theme.WHITE), 16))
    painter.setBrush(QColor(theme.RED))
    side = pixmap.width() / pixmap.devicePixelRatio()
    painter.drawEllipse(int(side * 0.52), int(side * 0.52), int(side * 0.45), int(side * 0.45))
    painter.end()
    return QIcon(pixmap)


def red_dot():
    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(theme.RED))
    painter.drawEllipse(6, 6, 20, 20)
    painter.end()
    return QIcon(pixmap)


class Tray(QSystemTrayIcon):
    def __init__(self, entries, on_click):
        super().__init__(resources.icon())
        self.menu = QMenu()
        self.update_action = None
        self.hotkey_name = None
        self.sources = {}
        self.update_version = None
        self.on_message_click = None
        self.redirect = None
        for entry in entries:
            if entry is None:
                self.menu.addSeparator()
            else:
                self._add(*entry)
        self.setContextMenu(self.menu)
        self.activated.connect(
            lambda reason: reason == QSystemTrayIcon.Trigger and on_click())
        self.messageClicked.connect(lambda: self.on_message_click and self.on_message_click())
        self.show()

    def _add(self, text, slot, before=None):
        action = QAction(tr(text), self.menu)
        self.sources[action] = text
        action.triggered.connect(lambda _=False: slot())
        if before:
            self.menu.insertAction(before, action)
        else:
            self.menu.addAction(action)
        return action

    def offer_update(self, version, slot):
        if not self.update_action:
            first = self.menu.actions()[0]
            self.update_action = self._add("", slot, before=first)
            self.menu.insertSeparator(first)
            font = self.update_action.font()
            font.setBold(True)
            self.update_action.setFont(font)
            self.update_action.setIcon(red_dot())
            self.setIcon(with_badge(self.icon()))
        self.update_version = version
        self.retranslate()

    def retranslate(self):
        for action, source in self.sources.items():
            action.setText(tr(source))
        if self.update_action:
            text = tr("Atualizar: instalar a versão {version}")
            self.update_action.setText(text.format(version=self.update_version))
        self._refresh_tooltip()

    def set_hotkey(self, name):
        self.hotkey_name = name
        self._refresh_tooltip()

    def _refresh_tooltip(self):
        action = (tr("pressione {hotkey}").format(hotkey=self.hotkey_name) if self.hotkey_name
                  else tr("clique para capturar"))
        update = tr("Atualização disponível") + "\n" if self.update_action else ""
        self.setToolTip(f"{update}{APP_NAME} {VERSION}, {action}")

    def notify(self, text, warning=False, on_click=None, sound="windows", sound_file=""):
        if self.redirect and self.redirect(text, warning, on_click):
            return
        self.on_message_click = on_click
        if sound != "windows" and notifications.show_silent(APP_NAME, text, warning):
            notifications.play(sound, sound_file)
            return
        icon = QSystemTrayIcon.Warning if warning else resources.icon()
        self.showMessage(APP_NAME, text, icon, 5000)
