from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QPainter, QShortcut
from PySide6.QtWidgets import QHBoxLayout, QStackedWidget, QWidget

from flagra import APP_NAME
from flagra.core import resources
from flagra.core.i18n import tr
from flagra.ui import theme
from flagra.ui.components import glass, motion
from flagra.ui.components.about_me import AboutMe
from flagra.ui.components.loader import Intro
from flagra.ui.components.overlays import Modal, toast
from flagra.ui.panel.gallery import GalleryPage
from flagra.ui.panel.home import HomePage
from flagra.ui.panel.settings import SettingsPage
from flagra.ui.panel.sidebar import Sidebar

STYLE = f"""
QWidget#panel {{ background: {theme.BACKGROUND}; }}
QFrame#side {{ background: {theme.SIDE}; border: 0; border-right: 1px solid {theme.BORDER}; }}
QLabel {{ color: {theme.TEXT}; background: transparent; border: 0; }}
QLabel#heading {{ font-size: 28px; font-weight: 800; }}
QLabel#dialog {{ font-size: 18px; font-weight: 800; }}
QLabel#title {{ font-size: 14px; font-weight: 700; }}
QLabel#muted {{ color: {theme.MUTED}; }}
QLabel#section {{ color: {theme.TEXT}; font-size: 15px; font-weight: 700; }}
QLabel#brand {{ font-size: 17px; font-weight: 800; }}
QLabel#version {{ color: {theme.MUTED}; font-family: Consolas; font-size: 12px; }}
QLabel#ink {{ color: {theme.BLACK}; font-size: 21px; font-weight: 800; }}
QLabel#key {{
    background: #262626; border-bottom: 7px solid #000000;
    border-radius: 14px; padding: 11px 22px; font-family: Consolas; font-size: 22px; font-weight: 700;
}}
QLabel#cap {{
    background: {theme.RAISED}; border-bottom: 3px solid #000000;
    border-radius: 7px; padding: 3px 9px; font-family: Consolas; font-size: 12px; font-weight: 700;
}}
QFrame#modal {{ background: {theme.SURFACE}; border: 1px solid #3A3A3A; border-radius: 22px; }}
QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: 0; }}
"""

MARGINS = (30, 24, 30, 18)


class Fade(QWidget):
    def __init__(self, parent, pixmap):
        super().__init__(parent)
        self.pixmap = pixmap
        self.opacity = 1.0
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setGeometry(parent.rect())
        self.show()
        motion.animate(self, 1.0, 0.0, self._step, done=self.deleteLater)

    def _step(self, value):
        self.opacity = value
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setOpacity(self.opacity)
        painter.drawPixmap(0, 0, self.pixmap)


class Panel(QWidget):
    NAMES = ("Início", "Meus prints", "Ajustes")
    presented = False

    def __init__(self, app):
        super().__init__()
        self.setObjectName("panel")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setFocusPolicy(Qt.ClickFocus)
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(resources.icon())
        self.setStyleSheet(STYLE)
        self.resize(1000, 700)
        self.setMinimumSize(920, 660)

        self.pages = QStackedWidget()
        self.home = HomePage(app, self)
        self.gallery = GalleryPage(app, self)
        self.settings = SettingsPage(app, self)
        for page in (self.home, self.gallery, self.settings):
            page.layout().setContentsMargins(*MARGINS)
            self.pages.addWidget(page)

        self.updates = app.updates
        self.menu = Sidebar(self.NAMES, self.go, lambda: self.home.start_capture(250),
                            self.settings.tabs.values())
        self.menu.download.clicked.connect(app.updates.offer)
        app.updates.changed.connect(self.refresh_update)
        self.refresh_update()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.menu)
        layout.addWidget(self.pages, 1)

        self.about = AboutMe(self)
        self.about.copied.connect(lambda name: self.notify(tr("Copiei {name}.").format(name=name)))
        self._place_about()
        QShortcut(QKeySequence("Esc"), self, activated=self.escape)
        for index in range(len(self.NAMES)):
            QShortcut(QKeySequence(f"Ctrl+{index + 1}"), self, activated=lambda i=index: self.go(i))

    def refresh_update(self):
        self.menu.show_update(self.updates.release)

    def _place_about(self):
        self.about.move(6, self.height() - self.about.height() - 8)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._place_about()

    def showEvent(self, event):
        super().showEvent(event)
        glass.dark_title_bar(self)

    def go(self, index):
        if index != self.pages.currentIndex():
            before = self.grab(self.pages.geometry())
            self.pages.setCurrentIndex(index)
            page = self.pages.currentWidget()
            Fade(self.pages, before)
            motion.animate(self, 14, 0, lambda y: page.move(0, y))
        self.pages.currentWidget().refresh()
        self.menu.select(index)

    def escape(self):
        modals = [modal for modal in self.findChildren(Modal) if modal.isVisible() and not modal.closing]
        if modals:
            modals[-1].dismiss()
        else:
            self.close()

    def open(self, index=None):
        self.show()
        self.setWindowState(self.windowState() & ~Qt.WindowMinimized)
        self.raise_()
        self.activateWindow()
        self.setFocus()
        self.layout().activate()
        self._place_about()
        current = self.pages.currentIndex() if index is None else index
        self.pages.setCurrentIndex(current)
        self.pages.currentWidget().refresh()
        self.menu.select(current, animated=False)
        if not Panel.presented:
            Panel.presented = True
            Intro(self, tr("Abrindo o painel"))

    def notify(self, text, warning=False, on_click=None):
        picking = self.pages.currentWidget() is self.gallery and self.gallery.picking
        toast(self, text, warning, on_click, margin=92 if picking else 16)
