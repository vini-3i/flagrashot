from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QIcon, QKeySequence, QPainter, QPixmap, QShortcut
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QStackedWidget, QVBoxLayout, QWidget

from flagra import APP_NAME, VERSION
from flagra.core import resources
from flagra.core.i18n import tr
from flagra.ui import theme
from flagra.ui.components import glass, motion
from flagra.ui.components.about_me import AboutMe
from flagra.ui.components.controls import Button, DownloadButton
from flagra.ui.components.overlays import Modal, Tooltip, toast
from flagra.ui.panel.gallery import GalleryPage
from flagra.ui.panel.home import HomePage
from flagra.ui.panel.settings import SettingsPage

STYLE = f"""
QWidget#panel {{ background: {theme.BACKGROUND}; }}
QLabel {{ color: {theme.TEXT}; background: transparent; border: 0; }}
QLabel#heading {{ font-size: 30px; font-weight: 800; }}
QLabel#title {{ font-size: 16px; font-weight: 700; }}
QLabel#muted {{ color: {theme.MUTED}; }}
QLabel#section {{ color: {theme.MUTED}; font-size: 11px; font-weight: 700; }}
QLabel#brand {{ font-size: 15px; font-weight: 700; }}
QLabel#version {{ color: {theme.MUTED}; font-family: Consolas; font-size: 12px; }}
QLabel#key {{
    background: rgba(255, 255, 255, 20); border: 1px solid rgba(255, 255, 255, 46);
    border-bottom: 6px solid rgba(0, 0, 0, 150);
    border-radius: 14px; padding: 10px 20px; font-family: Consolas; font-size: 20px; font-weight: 700;
}}
QFrame#modal {{ background: rgba(30, 30, 30, 244); border: 1px solid rgba(255, 255, 255, 36); border-radius: 22px; }}
QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: 0; }}
"""

MARGINS = (32, 16, 32, 20)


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


class Menu(QFrame):
    ICONS = ("inicio", "prints", "ajustes")

    def __init__(self, names, choose):
        super().__init__()
        self.setObjectName("island")
        self.setFixedHeight(54)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 7, 9, 7)
        layout.setSpacing(4)

        logo = QLabel()
        logo.setPixmap(resources.pixmap("icon").scaled(28, 28, Qt.KeepAspectRatio,
                                                       Qt.SmoothTransformation))
        brand = QLabel(APP_NAME)
        brand.setObjectName("brand")
        layout.addWidget(logo)
        layout.addSpacing(5)
        layout.addWidget(brand)
        layout.addStretch()

        self.marker = QFrame(self)
        self.marker.setStyleSheet(f"background: {theme.YELLOW}; border-radius: 18px;")
        self.current = 0
        self.buttons = []
        for index, name in enumerate(names):
            button = Button(tr(name), "nav")
            button.setIcon(QIcon(str(resources.ASSETS / "tools" / f"{self.ICONS[index]}.png")))
            button.clicked.connect(lambda _=False, i=index: choose(i))
            layout.addWidget(button)
            self.buttons.append(button)
        layout.addStretch()
        version = QLabel(f"v{VERSION}")
        version.setObjectName("version")
        version.setToolTip(tr("Versão {version}").format(version=VERSION))
        self.download = DownloadButton()
        self.download_tip = Tooltip(self.download, "")
        self.download.hide()
        layout.addWidget(version)
        layout.addSpacing(6)
        layout.addWidget(self.download)
        layout.addSpacing(6)

    def show_update(self, release):
        self.download.setVisible(release is not None)
        if release:
            text = tr("Instalar a versão {version}").format(version=release.version)
            self.download_tip.text = text
            self.download.setAccessibleName(text)
        self.follow()

    def paintEvent(self, _event):
        glass.paint(self, QPainter(self), 27)

    def select(self, index, animated=True):
        self.current = index
        for number, button in enumerate(self.buttons):
            button.set_style("current" if number == index else "nav")
        self.marker.lower()
        if not animated or self.marker.width() <= 1:
            self.marker.setGeometry(self.buttons[index].geometry())
            return
        start = QRect(self.marker.geometry())

        def slide(amount):
            end = self.buttons[self.current].geometry()
            self.marker.setGeometry(round(start.x() + (end.x() - start.x()) * amount), end.y(),
                                    round(start.width() + (end.width() - start.width()) * amount),
                                    end.height())

        motion.animate(self, 0.0, 1.0, slide)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.follow()

    def follow(self):
        self.layout().activate()
        self.marker.setGeometry(self.buttons[self.current].geometry())


class Panel(QWidget):
    NAMES = ("Início", "Meus prints", "Ajustes")

    def __init__(self, app):
        super().__init__()
        self.setObjectName("panel")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setFocusPolicy(Qt.ClickFocus)
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(resources.icon())
        self.setStyleSheet(STYLE)
        self.ground = self.frost = None
        self.resize(940, 680)
        self.setMinimumSize(860, 640)

        self.pages = QStackedWidget()
        self.home = HomePage(app, self)
        self.gallery = GalleryPage(app, self)
        self.settings = SettingsPage(app, self)
        for page in (self.home, self.gallery, self.settings):
            left, top, right, bottom = MARGINS
            if page is not self.home:
                bottom = 80
            page.layout().setContentsMargins(left, top, right, bottom)
            self.pages.addWidget(page)

        self.updates = app.updates
        self.menu = Menu(self.NAMES, self.go)
        self.menu.download.clicked.connect(app.updates.offer)
        app.updates.changed.connect(self.refresh_update)
        self.refresh_update()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 14, 0, 0)
        layout.setSpacing(0)
        bar = QHBoxLayout()
        bar.setContentsMargins(20, 0, 20, 0)
        bar.addWidget(self.menu)
        layout.addLayout(bar)
        layout.addWidget(self.pages)

        self.about = AboutMe(self)
        self.about.copied.connect(lambda name: self.notify(tr("Copiei {name}.").format(name=name)))
        self._place_about()
        QShortcut(QKeySequence("Esc"), self, activated=self.escape)
        for index in range(len(self.NAMES)):
            QShortcut(QKeySequence(f"Ctrl+{index + 1}"), self, activated=lambda i=index: self.go(i))

    def refresh_update(self):
        self.menu.show_update(self.updates.release)

    def _place_about(self):
        self.about.move(self.width() - self.about.width() - 14,
                        self.height() - self.about.height() - 10)
        self.about.raise_()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.ground, self.frost = glass.backdrop(self.size())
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
            motion.animate(self, 12, 0, lambda y: page.move(0, y))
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

    def notify(self, text, warning=False, on_click=None):
        toast(self, text, warning, on_click, top=self.menu.geometry().bottom() + 10)

    def paintEvent(self, _event):
        if self.ground is None:
            self.ground, self.frost = glass.backdrop(self.size())
        QPainter(self).drawPixmap(0, 0, self.ground)
