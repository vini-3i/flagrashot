from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from flagra import VERSION
from flagra.core import resources
from flagra.core.i18n import tr
from flagra.ui import theme
from flagra.ui.components import motion
from flagra.ui.components.controls import Button, DownloadButton
from flagra.ui.components.overlays import Tooltip

WIDTH = 216
SETTINGS = 2


class Sidebar(QFrame):
    ICONS = ("inicio", "prints", "ajustes")

    def __init__(self, names, choose, capture, sections):
        super().__init__()
        self.setObjectName("side")
        self.setFixedWidth(WIDTH)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 18, 14, 14)
        layout.setSpacing(4)

        brand = QHBoxLayout()
        brand.setContentsMargins(6, 0, 0, 0)
        logo = QLabel()
        logo.setPixmap(resources.pixmap("icon").scaled(30, 30, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        name = QLabel(f'Flagra<span style="color: {theme.YELLOW}">Shot</span>')
        name.setObjectName("brand")
        brand.addWidget(logo)
        brand.addSpacing(4)
        brand.addWidget(name)
        brand.addStretch()
        layout.addLayout(brand)
        layout.addSpacing(14)

        self.capture = Button(tr("Capturar tela"), "primary")
        self.capture.clicked.connect(lambda _=False: capture())
        layout.addWidget(self.capture)
        layout.addSpacing(12)

        self.marker = QFrame(self)
        self.marker.setStyleSheet(f"background: {theme.RAISED}; border-radius: 18px;")
        self.current = 0
        self.buttons = []
        for index, text in enumerate(names):
            button = Button(tr(text), "nav", Qt.AlignLeft)
            button.setIcon(QIcon(str(resources.ASSETS / "tools" / f"{self.ICONS[index]}.png")))
            button.clicked.connect(lambda _=False, i=index: choose(i))
            layout.addWidget(button)
            self.buttons.append(button)

        self.sections = QWidget()
        inner = QVBoxLayout(self.sections)
        inner.setContentsMargins(26, 2, 0, 0)
        inner.setSpacing(0)
        for tab in sections:
            inner.addWidget(tab)
        self.sections.setMaximumHeight(0)
        layout.addWidget(self.sections)
        layout.addStretch()

        foot = QHBoxLayout()
        foot.setContentsMargins(58, 0, 4, 0)
        version = QLabel(f"v{VERSION}")
        version.setObjectName("version")
        version.setFixedHeight(40)
        version.setToolTip(tr("Versão {version}").format(version=VERSION))
        self.download = DownloadButton()
        self.download_tip = Tooltip(self.download, "")
        self.download.hide()
        foot.addWidget(version)
        foot.addStretch()
        foot.addWidget(self.download)
        layout.addLayout(foot)

    def show_update(self, release):
        self.download.setVisible(release is not None)
        if release:
            text = tr("Instalar a versão {version}").format(version=release.version)
            self.download_tip.text = text
            self.download.setAccessibleName(text)

    def select(self, index, animated=True):
        self.current = index
        for number, button in enumerate(self.buttons):
            button.set_style("selected" if number == index else "nav")
        self.marker.lower()
        height = self.sections.sizeHint().height() if index == SETTINGS else 0
        if not animated or self.marker.width() <= 1:
            self.sections.setMaximumHeight(height)
            self.follow()
            return
        start = QRect(self.marker.geometry())
        end = self.buttons[index].geometry()
        motion.animate(self, float(start.y()), float(end.y()),
                       lambda y: self.marker.setGeometry(end.x(), round(y), end.width(), end.height()))
        if height != self.sections.maximumHeight():
            motion.animate(self, min(self.sections.maximumHeight(), self.sections.sizeHint().height()), height,
                           self.sections.setMaximumHeight)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.follow()

    def follow(self):
        self.layout().activate()
        self.marker.setGeometry(self.buttons[self.current].geometry())
