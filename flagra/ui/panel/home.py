from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from flagra import VERSION
from flagra.core import badges, resources
from flagra.core.i18n import tr
from flagra.services import storage
from flagra.ui import diagnosis
from flagra.ui import theme
from flagra.ui.components.controls import Badge, Button, Card, SelectionFrame
from flagra.ui.components.overlays import Popover
from flagra.ui.components.tiles import ActionTile, ShotTile
from flagra.ui.panel.shortcuts import shortcut_grid

RECENT = 4


def label(text, name=""):
    widget = QLabel(text)
    widget.setObjectName(name)
    widget.setWordWrap(True)
    return widget


class HomePage(QWidget):
    def __init__(self, app, panel):
        super().__init__()
        self.app = app
        self.panel = panel
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        self._build_header(layout)
        self._build_news(layout)
        self._build_hero(layout)
        self._build_actions(layout)
        self._build_recent(layout)
        layout.addStretch()
        self._build_footer(layout)
        app.updates.changed.connect(self.refresh)
        self.refresh()


    def _build_header(self, layout):
        head = QHBoxLayout()
        names = QVBoxLayout()
        names.setSpacing(0)
        names.addWidget(label(tr("Início"), "heading"))
        subtitle = label(tr("Capture, marque e mande."), "muted")
        subtitle.setWordWrap(False)
        names.addWidget(subtitle)
        head.addLayout(names)
        head.addStretch()
        self.update_button = Button(tr("Verificar atualização"))
        self.update_button.clicked.connect(self.update_now)
        head.addWidget(self.update_button)
        layout.addLayout(head)

    def _build_news(self, layout):
        self.release_card = Card(fill=theme.RAISED)
        self.release_card.body.setContentsMargins(18, 10, 12, 10)
        row = QHBoxLayout()
        self.status = QLabel()
        self.status.setObjectName("title")
        row.addWidget(self.status, 1)
        self.install_button = Button(tr("Instalar agora"), "primary")
        self.install_button.clicked.connect(self.update_now)
        row.addWidget(self.install_button)
        self.release_card.body.addLayout(row)
        layout.addWidget(self.release_card)

    def _build_hero(self, layout):
        hero = Card(fill=theme.YELLOW)
        hero.body.setContentsMargins(14, 12, 26, 0)
        row = QHBoxLayout()
        column = QVBoxLayout()
        column.setSpacing(6)
        keys = QHBoxLayout()
        keys.setSpacing(10)
        self.key = QLabel()
        self.key.setObjectName("key")
        self.hint = label("", "ink")
        self.frame = SelectionFrame(self.key, theme.BLACK)
        keys.addWidget(self.frame)
        keys.addWidget(self.hint, 1)
        column.addLayout(keys)
        buttons = QHBoxLayout()
        buttons.setContentsMargins(6, 0, 0, 16)
        change = Button(tr("Trocar atalho"), "dark")
        change.clicked.connect(self.change_key)
        help_button = Button(tr("O PrtSc não funciona?"), "outline")
        help_button.clicked.connect(diagnosis.run_diagnosis)
        buttons.addWidget(change)
        buttons.addWidget(help_button)
        buttons.addStretch()
        column.addLayout(buttons)
        row.addLayout(column, 1)
        mascot = QLabel()
        picture = resources.pixmap("mascot").scaledToWidth(284, Qt.SmoothTransformation)
        picture.setDevicePixelRatio(2)
        mascot.setPixmap(picture)
        row.addWidget(mascot, alignment=Qt.AlignBottom)
        hero.body.addLayout(row)
        layout.addWidget(hero)

    def _build_actions(self, layout):
        row = QHBoxLayout()
        row.setSpacing(10)
        self.tiles = {}
        for key, title, detail, icon, slot in (
                ("gif", tr("Gravar GIF"), tr("Grave um trecho"), "gravar", self.record_gif),
                ("delay", tr("Em 3 segundos"), tr("Abra um menu antes"), "relogio", lambda: self.start_capture(3000)),
                ("again", tr("Última área"), tr("O mesmo recorte"), "refazer", self.repeat_area),
                ("folder", tr("Abrir pasta"), tr("Onde ficam os prints"), "pasta", self.app.open_folder)):
            tile = ActionTile(title, detail, icon)
            tile.clicked.connect(lambda _=False, run=slot: run())
            row.addWidget(tile, 1)
            self.tiles[key] = tile
        layout.addLayout(row)

    def _build_recent(self, layout):
        head = QHBoxLayout()
        head.addWidget(label(tr("Recentes"), "section"))
        head.addStretch()
        self.all_button = Button(tr("Ver todos"), "ghost")
        self.all_button.clicked.connect(lambda: self.panel.go(1))
        head.addWidget(self.all_button)
        layout.addLayout(head)
        self.recent_row = QHBoxLayout()
        self.recent_row.setSpacing(10)
        layout.addLayout(self.recent_row)
        self.empty = label(tr("Nada por aqui ainda. O primeiro print aparece neste lugar."), "muted")
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setFixedHeight(112)
        layout.addWidget(self.empty)
        self.shots = []
        self.shown = None

    def _build_footer(self, layout):
        footer = QHBoxLayout()
        footer.setContentsMargins(0, 0, 0, 0)
        self.keys_button = Button(tr("Ver atalhos"), "ghost")
        self.keys_button.clicked.connect(self.show_shortcuts)
        footer.addWidget(self.keys_button)
        self.news_button = Button(tr("Novidades"), "ghost")
        self.news_button.clicked.connect(self.show_news)
        footer.addWidget(self.news_button)
        self.news_badge = Badge.of(badges.NEW)
        footer.addWidget(self.news_badge)
        footer.addStretch()
        layout.addLayout(footer)


    def refresh(self):
        hotkey = self.app.tray.hotkey_name
        self.key.setText(hotkey or tr("Ocupado"))
        self.frame.updateGeometry()
        self.hint.setText(tr("Aperte em qualquer lugar para capturar.") if hotkey
                          else tr("Outro programa usa o atalho. Troque em Ajustes."))
        release = self.app.updates.release
        self.release_card.setVisible(release is not None)
        self.update_button.setVisible(release is None)
        if release:
            self.status.setText(tr("Saiu a {new}. Você está na {version}.").format(new=release.version,
                                                                              version=VERSION))
        self.news_badge.setVisible(any(kind == badges.NEW for _, kind in badges.current(self.app.config)))
        self.refresh_recent()

    def refresh_recent(self):
        stamps = []
        for path in storage.recent(self.app.config.get("pasta"), RECENT):
            try:
                stamps.append((path, path.stat().st_mtime))
            except OSError:
                pass
        if stamps == self.shown:
            return
        self.shown = stamps
        while self.recent_row.count():
            widget = self.recent_row.takeAt(0).widget()
            if widget:
                widget.hide()
                widget.deleteLater()
        self.shots = []
        for path, _ in stamps:
            tile = ShotTile(path, tr("Copiar"))
            tile.clicked.connect(lambda _=False, p=path: self.app.copy_file(p))
            self.recent_row.addWidget(tile, 1)
            self.shots.append(tile)
        if self.shots:
            for _ in range(RECENT - len(self.shots)):
                self.recent_row.addStretch(1)
        self.empty.setVisible(not self.shots)
        self.all_button.setVisible(bool(self.shots))


    def update_now(self):
        if self.app.updates.release:
            self.app.updates.offer()
        else:
            self.app.updates.check_now()

    def start_capture(self, delay):
        self.panel.hide()
        QTimer.singleShot(delay, self.app.session.start)

    def change_key(self):
        self.panel.settings.show_section("captura")
        self.panel.go(2)

    def record_gif(self):
        self.panel.hide()
        QTimer.singleShot(250, self.app.session.start_gif)

    def repeat_area(self):
        self.panel.hide()
        QTimer.singleShot(250, self.app.session.repeat_area)

    def show_news(self):
        popover = Popover(self)
        features = badges.current(self.app.config)
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(4)
        columns = 3 if len(features) > 18 else 2
        rows = -(-len(features) // columns)
        for index, (feature, kind) in enumerate(features):
            _, _, name, detail = badges.FEATURES[feature]
            item = QVBoxLayout()
            item.setContentsMargins(8, 6, 8, 4)
            item.setSpacing(2)
            head = QHBoxLayout()
            title = QLabel(tr(name))
            title.setObjectName("title")
            head.addWidget(title)
            head.addSpacing(8)
            head.addWidget(Badge.of(kind))
            head.addStretch()
            item.addLayout(head)
            text = QLabel(tr(detail))
            text.setObjectName("muted")
            item.addWidget(text)
            grid.addLayout(item, index % rows, index // rows)
        popover.body.addLayout(grid)
        if not features:
            popover.body.addWidget(label(tr("Nada de novo por enquanto."), "muted"))
        popover.open_at(self.news_button)

    def show_shortcuts(self):
        popover = Popover(self)
        popover.body.addLayout(shortcut_grid())
        popover.open_at(self.keys_button)
