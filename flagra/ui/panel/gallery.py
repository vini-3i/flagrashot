from datetime import datetime

from PySide6.QtCore import QFile, QMimeData, QSize, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QDrag, QGuiApplication, QIcon, QImageReader, QPixmap
from PySide6.QtWidgets import (QApplication, QGridLayout, QHBoxLayout, QLabel, QScrollArea,
                               QVBoxLayout, QWidget)

from flagra.core import badges, resources
from flagra.core.i18n import tr
from flagra.services import compose, favorites, storage, tutorial
from flagra.ui.components.controls import Badge, Button, Card
from flagra.ui.components.overlays import Modal, Popover, Tooltip
from flagra.ui.tutorial import TutorialDialog

COLUMNS, PAGE = 3, 12
ALL = 100_000
THUMB = QSize(150, 96)


def thumbnail(path):
    reader = QImageReader(str(path))
    size = reader.size()
    if size.isValid():
        reader.setScaledSize(size.scaled(THUMB, Qt.KeepAspectRatio))
    return QPixmap.fromImage(reader.read())


class Thumbnail(QLabel):
    def __init__(self, path, open_file=None):
        super().__init__()
        self.path = path
        self.open_file = open_file
        self.pressed = None
        self.setPixmap(thumbnail(path))
        self.setAlignment(Qt.AlignCenter)
        self.setFixedHeight(THUMB.height())
        self.setCursor(Qt.OpenHandCursor)

    def mousePressEvent(self, event):
        self.pressed = event.position() if event.button() == Qt.LeftButton else None

    def mouseMoveEvent(self, event):
        if self.pressed is None or not event.buttons() & Qt.LeftButton:
            return
        if (event.position() - self.pressed).manhattanLength() >= QApplication.startDragDistance():
            self.pressed = None
            self.start_drag()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton and self.open_file:
            self.open_file(self.path)

    def drag_data(self):
        data = QMimeData()
        data.setUrls([QUrl.fromLocalFile(str(self.path))])
        return data

    def start_drag(self):
        drag = QDrag(self)
        drag.setMimeData(self.drag_data())
        drag.setPixmap(self.pixmap())
        drag.exec(Qt.CopyAction)


class GalleryPage(QWidget):
    def __init__(self, app, panel):
        super().__init__()
        self.app = app
        self.panel = panel
        layout = QVBoxLayout(self)
        head = QHBoxLayout()
        title = QLabel(tr("Meus prints"))
        title.setObjectName("heading")
        self.folder_button = Button(tr("Abrir pasta"))
        self.folder_button.clicked.connect(app.open_folder)
        head.addWidget(title)
        head.addStretch()
        self.picking = False
        self.chosen = []
        self.only_favorites = False
        self.limit = PAGE
        kind = badges.badge(app.config, "favoritos")
        if kind:
            head.addWidget(Badge.of(kind))
        self.favorite_button = Button(tr("Favoritos"))
        self.favorite_button.clicked.connect(self.toggle_filter)
        self.column_button = Button(tr("Em coluna"), "primary")
        self.column_button.clicked.connect(lambda: self.join(False))
        self.row_button = Button(tr("Lado a lado"), "primary")
        self.row_button.clicked.connect(lambda: self.join(True))
        self.steps_button = Button(tr("Passo a passo"), "primary")
        self.steps_button.clicked.connect(self.steps)
        self.join_button = Button(tr("Juntar prints"))
        self.join_button.clicked.connect(self.toggle_picking)
        for button in (self.favorite_button, self.column_button, self.row_button, self.steps_button,
                       self.join_button, self.folder_button):
            head.addWidget(button)
        layout.addLayout(head)
        self.tip = QLabel()
        self.tip.setObjectName("muted")
        layout.addWidget(self.tip)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        column = QVBoxLayout(content)
        column.setContentsMargins(0, 8, 8, 0)
        column.setAlignment(Qt.AlignTop)
        self.grid = QGridLayout()
        self.grid.setSpacing(10)
        column.addLayout(self.grid)
        self.more_button = Button(tr("Ver mais"))
        self.more_button.clicked.connect(self.show_more)
        column.addWidget(self.more_button, alignment=Qt.AlignHCenter)
        scroll.setWidget(content)
        layout.addWidget(scroll)
        self.cards = []

    def files(self):
        folder = self.app.config.get("pasta")
        if self.only_favorites:
            marked = favorites.load(self.app.config)
            return [path for path in storage.recent(folder, ALL) if str(path) in marked], False
        found = storage.recent(folder, self.limit + 1)
        return found[:self.limit], len(found) > self.limit

    def refresh(self):
        while self.grid.count():
            widget = self.grid.takeAt(0).widget()
            widget.hide()
            widget.deleteLater()
        self.cards = []
        several = self.picking and len(self.chosen) > 1
        for button in (self.column_button, self.row_button, self.steps_button):
            button.setVisible(several)
        self.favorite_button.setVisible(not self.picking)
        self.folder_button.setVisible(not self.picking)
        self.favorite_button.set_style("primary" if self.only_favorites else "plain")
        self.tip.setText(tr("Clique em Escolher na ordem em que quer juntar.") if self.picking
                         else tr("Arraste uma imagem para mandar em outro programa. Dois cliques abrem."))
        files, more = self.files()
        self.more_button.setVisible(more)
        if not files:
            self.grid.addWidget(self._empty(), 0, 0, 1, COLUMNS)
            return
        marked = favorites.load(self.app.config)
        for index, path in enumerate(files):
            card = self._card(path, str(path) in marked)
            self.grid.addWidget(card, index // COLUMNS, index % COLUMNS)
            self.cards.append(card)

    def _empty(self):
        card = Card()
        if self.only_favorites:
            card.body.addWidget(QLabel(tr("Nenhum favorito ainda.\nClique na estrela de um print.")))
            return card
        card.body.addWidget(QLabel(tr("Nenhum print salvo ainda.\nOs que você salvar aparecem aqui.")))
        capture = Button(tr("Capturar tela"), "primary")
        capture.clicked.connect(lambda: self.panel.home.start_capture(250))
        card.body.addWidget(capture, alignment=Qt.AlignLeft)
        return card

    def toggle_filter(self):
        self.only_favorites = not self.only_favorites
        self.refresh()

    def toggle_favorite(self, path):
        favorites.toggle(self.app.config, path)
        self.refresh()

    def show_more(self):
        self.limit += PAGE
        self.refresh()

    def _card(self, path, favorite):
        card = Card(hover_border=True)
        picture = Thumbnail(path, self.open_file)
        card.body.addWidget(picture)
        row = QHBoxLayout()
        when = datetime.fromtimestamp(path.stat().st_mtime)
        date = QLabel(when.strftime(tr("%d/%m às %H:%M")))
        date.setObjectName("muted")
        Tooltip(date, path.name)
        if self.picking:
            place = self.chosen.index(path) + 1 if path in self.chosen else 0
            more = Button(tr("{number}º").format(number=place) if place else tr("Escolher"),
                          "primary" if place else "plain")
            more.clicked.connect(lambda: self.choose(path))
        else:
            more = Button("•••", "ghost")
            more.clicked.connect(lambda: self.menu(path, more))
        row.addWidget(date)
        row.addStretch()
        if not self.picking:
            star = Button("", "ghost")
            icon = "favorito" if favorite else "estrela"
            star.setIcon(QIcon(str(resources.ASSETS / "tools" / f"{icon}.png")))
            star.setFixedWidth(48)
            star.setAccessibleName(tr("Favoritos"))
            star.clicked.connect(lambda: self.toggle_favorite(path))
            Tooltip(star, tr("Tirar dos favoritos") if favorite else tr("Favoritar: a limpeza não apaga"))
            row.addWidget(star)
        row.addWidget(more)
        card.body.addLayout(row)
        return card

    def menu(self, path, anchor):
        popover = Popover(self)
        for text, action, style in (("Copiar", lambda: self.app.copy_file(path), "ghost"),
                                    ("Editar", lambda: self.edit(path), "ghost"),
                                    ("Fixar na tela", lambda: self.pin(path), "ghost"),
                                    ("Abrir", lambda: self.open_file(path), "ghost"),
                                    ("Excluir", lambda: self.confirm_delete(path), "danger")):
            button = Button(tr(text), style, Qt.AlignLeft)
            button.setMinimumWidth(150)
            button.clicked.connect(lambda _=False, run=action: (popover.close(), run()))
            popover.body.addWidget(button)
        popover.open_at(anchor)

    def toggle_picking(self):
        self.picking = not self.picking
        self.chosen = []
        self.join_button.setText(tr("Cancelar") if self.picking else tr("Juntar prints"))
        self.join_button.updateGeometry()
        self.refresh()

    def choose(self, path):
        if path in self.chosen:
            self.chosen.remove(path)
        else:
            self.chosen.append(path)
        self.refresh()

    def join(self, side_by_side):
        images = [QPixmap(str(path)) for path in self.chosen]
        if len(images) < 2 or any(image.isNull() for image in images):
            self.panel.notify(tr("Não consegui abrir esse print."), warning=True)
            return
        result = compose.join(images, side_by_side)
        saved = None
        if result:
            extension = self.app.config.get("formato")
            folder = storage.ensure_folder(self.app.config.get("pasta"))
            saved = storage.write_image(result, str(storage.new_path(folder, extension)), extension)
        if not saved:
            self.panel.notify(tr("Não deu para juntar esses prints."), warning=True)
            return
        QGuiApplication.clipboard().setPixmap(result)
        self.toggle_picking()
        self.panel.notify(tr("Prints juntados. A imagem foi salva e copiada."))

    def steps(self):
        TutorialDialog(self, list(self.chosen), self.save_steps).open()

    def save_steps(self, kind, title, captions):
        images = [QPixmap(str(path)).toImage() for path in self.chosen]
        if not images or any(image.isNull() for image in images):
            self.panel.notify(tr("Não consegui abrir esse print."), warning=True)
            return False
        folder = storage.ensure_folder(self.app.config.get("pasta"))
        path = storage.new_path(folder, kind)
        if kind == "pdf":
            saved = tutorial.write_pdf(path, images, captions, title)
        else:
            result = tutorial.as_image(images, captions, title)
            if result is None:
                self.panel.notify(tr("Ficou grande demais para uma imagem. Salve em PDF."), warning=True)
                return False
            saved = storage.write_image(result, str(path), "png")
            if saved:
                QGuiApplication.clipboard().setImage(result)
        if not saved:
            self.panel.notify(tr("Não deu para salvar o passo a passo."), warning=True)
            return False
        self.toggle_picking()
        self.panel.notify(tr("Passo a passo salvo. Clique para abrir a pasta."), on_click=self.app.open_folder)
        return True

    def edit(self, path):
        image = QPixmap(str(path))
        if image.isNull():
            self.panel.notify(tr("Não consegui abrir esse print."), warning=True)
            return
        self.panel.hide()
        self.app.session.edit(image)

    def pin(self, path):
        image = QPixmap(str(path))
        if image.isNull():
            self.panel.notify(tr("Não consegui abrir esse print."), warning=True)
            return
        screen = self.screen().availableGeometry()
        if image.width() > screen.width() * 0.6 or image.height() > screen.height() * 0.6:
            image = image.scaled(screen.size() * 0.6, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.app.session.pin(image, screen.center() - image.rect().center())

    def open_file(self, path):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def confirm_delete(self, path):
        Modal(self.panel, tr("Excluir este print?"), tr("{name} vai para a Lixeira do Windows.").format(name=path.name),
              tr("Excluir"), lambda: self.delete(path), danger=True).open()

    def delete(self, path):
        result = QFile.moveToTrash(str(path))
        if (result[0] if isinstance(result, tuple) else result):
            self.panel.notify(tr("Foi para a Lixeira."))
        else:
            self.panel.notify(tr("Não consegui excluir esse arquivo."), warning=True)
        self.refresh()
