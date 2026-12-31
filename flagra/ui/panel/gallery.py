from datetime import date, datetime

from PySide6.QtCore import QFile, QRectF, QSize, Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QDrag, QFont, QGuiApplication, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (QApplication, QGridLayout, QHBoxLayout, QLabel, QScrollArea,
                               QVBoxLayout, QWidget)

from flagra.core import resources
from flagra.core.i18n import tr
from flagra.services import compose, favorites, share, storage, tutorial
from flagra.ui import theme
from flagra.ui.components.controls import Button, Card, Segmented
from flagra.ui.components.overlays import Modal, Popover, Tooltip
from flagra.ui.components.pictures import SHARPNESS, cover, file_data, paint_cover, paint_tag
from flagra.ui.tutorial import TutorialDialog

COLUMNS, PAGE = 3, 12
ALL = 100_000
THUMB = QSize(240, 132)
FILTERS = {"todos": "Todos", "favoritos": "Favoritos"}
PERIODS = ((0, "Hoje"), (1, "Ontem"), (7, "Últimos 7 dias"))
OLDER = "Mais antigos"


def period(day, today):
    age = (today - day).days
    return next((name for limit, name in PERIODS if age <= limit), OLDER)


def icon_button(icon, name, slot):
    button = Button("", "ghost")
    button.setIcon(QIcon(str(resources.ASSETS / "tools" / f"{icon}.png")))
    button.setFixedSize(34, 34)
    button.setAccessibleName(name)
    button.clicked.connect(lambda _=False: slot())
    Tooltip(button, name)
    return button


class Thumbnail(QWidget):
    def __init__(self, path, open_file=None, choose=None):
        super().__init__()
        self.path = path
        self.open_file = open_file
        self.choose = choose
        self.place = 0
        self.pressed = None
        self.picture = cover(path, THUMB)
        self.setFixedHeight(THUMB.height())
        self.setCursor(Qt.PointingHandCursor if choose else Qt.OpenHandCursor)

    def set_place(self, place):
        self.place = place
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        box = QRectF(self.rect())
        paint_cover(painter, box, self.picture, 12)
        if storage.is_gif(self.path):
            paint_tag(painter, box, "GIF")
        if not self.choose:
            return
        painter.setRenderHint(QPainter.Antialiasing)
        if not self.place:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(0, 0, 0, 90))
            painter.drawRoundedRect(box, 12, 12)
        mark = QRectF(10, 10, 30, 30)
        painter.setPen(QColor(theme.BLACK if self.place else theme.WHITE))
        painter.setBrush(QColor(theme.YELLOW) if self.place else QColor(0, 0, 0, 120))
        painter.drawEllipse(mark)
        if self.place:
            font = QFont(painter.font())
            font.setPixelSize(15)
            font.setBold(True)
            painter.setFont(font)
            painter.drawText(mark, Qt.AlignCenter, str(self.place))

    def mousePressEvent(self, event):
        if self.choose and event.button() == Qt.LeftButton:
            self.choose(self.path)
            return
        self.pressed = event.position() if event.button() == Qt.LeftButton else None

    def mouseMoveEvent(self, event):
        if self.pressed is None or not event.buttons() & Qt.LeftButton:
            return
        if (event.position() - self.pressed).manhattanLength() >= QApplication.startDragDistance():
            self.pressed = None
            self.start_drag()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton and self.open_file and not self.choose:
            self.open_file(self.path)

    def start_drag(self):
        drag = QDrag(self)
        drag.setMimeData(file_data(self.path))
        picture = QPixmap(self.picture)
        picture.setDevicePixelRatio(SHARPNESS)
        drag.setPixmap(picture)
        drag.exec(Qt.CopyAction)


class ShotCard(Card):
    def __init__(self, page, path, taken, favorite):
        super().__init__(hover_border=True)
        self.path = path
        self.body.setContentsMargins(8, 8, 8, 6)
        self.body.setSpacing(4)
        self.picture = Thumbnail(path, page.open_file, page.choose if page.picking else None)
        self.body.addWidget(self.picture)
        row = QHBoxLayout()
        row.setContentsMargins(6, 0, 0, 0)
        row.setSpacing(0)
        stamp = QLabel(taken.strftime(tr("%d/%m às %H:%M")))
        stamp.setObjectName("muted")
        stamp.setFixedHeight(34)
        Tooltip(stamp, path.name)
        row.addWidget(stamp)
        row.addStretch()
        if not page.picking:
            row.addWidget(icon_button("copiar", tr("Copiar"), lambda: page.app.copy_file(path)))
            row.addWidget(icon_button("favorito" if favorite else "estrela",
                                      tr("Tirar dos favoritos") if favorite else tr("Favoritar: a limpeza não apaga"),
                                      lambda: page.toggle_favorite(path)))
            more = icon_button("mais", tr("Mais opções"), lambda: page.menu(path, more))
            row.addWidget(more)
        self.body.addLayout(row)


class GalleryPage(QWidget):
    def __init__(self, app, panel):
        super().__init__()
        self.app = app
        self.panel = panel
        layout = QVBoxLayout(self)
        head = QHBoxLayout()
        title = QLabel(tr("Meus prints"))
        title.setObjectName("heading")
        head.addWidget(title)
        head.addStretch()
        self.picking = False
        self.chosen = []
        self.only_favorites = False
        self.limit = PAGE
        self.filter = Segmented(FILTERS, "todos", label=lambda key: tr(FILTERS[key]))
        self.filter.changed.connect(self.show_filter)
        self.join_button = Button(tr("Juntar prints"))
        self.join_button.clicked.connect(self.toggle_picking)
        self.folder_button = Button(tr("Abrir pasta"))
        self.folder_button.clicked.connect(app.open_folder)
        for button in (self.filter, self.join_button, self.folder_button):
            head.addWidget(button)
        layout.addLayout(head)
        self.tip = QLabel()
        self.tip.setObjectName("muted")
        layout.addWidget(self.tip)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        column = QVBoxLayout(content)
        column.setContentsMargins(0, 4, 10, 12)
        column.setAlignment(Qt.AlignTop)
        self.grid = QGridLayout()
        self.grid.setSpacing(12)
        for number in range(COLUMNS):
            self.grid.setColumnStretch(number, 1)
        column.addLayout(self.grid)
        self.more_button = Button(tr("Ver mais"))
        self.more_button.clicked.connect(self.show_more)
        column.addWidget(self.more_button, alignment=Qt.AlignHCenter)
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)
        self.cards = []
        self._build_bar(layout)

    def _build_bar(self, layout):
        self.bar = Card(fill=theme.RAISED)
        self.bar.body.setContentsMargins(18, 10, 12, 10)
        row = QHBoxLayout()
        self.count = QLabel()
        self.count.setObjectName("title")
        row.addWidget(self.count, 1)
        self.column_button = Button(tr("Em coluna"), "primary")
        self.column_button.clicked.connect(lambda: self.join(False))
        self.row_button = Button(tr("Lado a lado"), "primary")
        self.row_button.clicked.connect(lambda: self.join(True))
        self.steps_button = Button(tr("Passo a passo"), "primary")
        self.steps_button.clicked.connect(self.steps)
        self.actions = (self.column_button, self.row_button, self.steps_button)
        for button in self.actions:
            row.addWidget(button)
        cancel = Button(tr("Cancelar"), "ghost")
        cancel.clicked.connect(self.toggle_picking)
        row.addWidget(cancel)
        self.bar.body.addLayout(row)
        layout.addWidget(self.bar)

    def files(self):
        folder = self.app.config.get("pasta")
        gifs = not self.picking
        if self.only_favorites:
            marked = favorites.load(self.app.config)
            return [path for path in storage.recent(folder, ALL, gifs) if str(path) in marked], False
        found = storage.recent(folder, self.limit + 1, gifs)
        return found[:self.limit], len(found) > self.limit

    def refresh(self):
        while self.grid.count():
            widget = self.grid.takeAt(0).widget()
            widget.hide()
            widget.deleteLater()
        self.cards = []
        self.bar.setVisible(self.picking)
        for button in (self.filter, self.join_button, self.folder_button):
            button.setVisible(not self.picking)
        self.show_places()
        self.tip.setText(tr("Clique nos prints na ordem em que quer juntar.") if self.picking
                         else tr("Arraste uma imagem para mandar em outro programa. Dois cliques abrem."))
        files, more = self.files()
        self.more_button.setVisible(more)
        if not files:
            self.grid.addWidget(self._empty(), 0, 0, 1, COLUMNS)
            return
        marked = favorites.load(self.app.config)
        today = date.today()
        shown, line, place = None, -1, COLUMNS
        for path in files:
            try:
                taken = datetime.fromtimestamp(path.stat().st_mtime)
            except OSError:
                continue
            name = period(taken.date(), today)
            if name != shown:
                shown, line, place = name, line + 1, COLUMNS
                heading = QLabel(tr(name))
                heading.setObjectName("section")
                self.grid.addWidget(heading, line, 0, 1, COLUMNS)
            if place == COLUMNS:
                line, place = line + 1, 0
            card = ShotCard(self, path, taken, str(path) in marked)
            self.grid.addWidget(card, line, place)
            self.cards.append(card)
            place += 1
        self.show_places()

    def show_places(self):
        for card in self.cards:
            card.picture.set_place(self.chosen.index(card.path) + 1 if card.path in self.chosen else 0)
        self.count.setText(tr("Escolhidos: {count}").format(count=len(self.chosen)))
        for button in self.actions:
            button.setEnabled(len(self.chosen) > 1)

    def _empty(self):
        card = Card()
        card.body.setContentsMargins(24, 34, 24, 34)
        card.body.setSpacing(14)
        owl = QLabel()
        picture = resources.pixmap("mascot").scaledToWidth(220, Qt.SmoothTransformation)
        picture.setDevicePixelRatio(2)
        owl.setPixmap(picture)
        text = QLabel(tr("Nenhum favorito ainda.\nClique na estrela de um print.") if self.only_favorites
                      else tr("Nenhum print salvo ainda.\nOs que você salvar aparecem aqui."))
        text.setAlignment(Qt.AlignCenter)
        text.setStyleSheet("font-size: 15px;")
        for widget in (owl, text):
            card.body.addWidget(widget, alignment=Qt.AlignHCenter)
        if not self.only_favorites:
            capture = Button(tr("Capturar tela"), "primary")
            capture.clicked.connect(lambda: self.panel.home.start_capture(250))
            card.body.addWidget(capture, alignment=Qt.AlignHCenter)
        return card

    def show_filter(self, name):
        self.only_favorites = name == "favoritos"
        self.refresh()

    def toggle_favorite(self, path):
        favorites.toggle(self.app.config, path)
        self.refresh()

    def show_more(self):
        self.limit += PAGE
        self.refresh()

    def menu(self, path, anchor):
        popover = Popover(self)
        still = not storage.is_gif(path)
        for text, action, style in (("Copiar", lambda: self.app.copy_file(path), "ghost"),
                                    ("Editar", lambda: self.edit(path), "ghost"),
                                    ("Fixar na tela", lambda: self.pin(path), "ghost"),
                                    ("Publicar link", lambda: self.publish(path), "ghost"),
                                    ("Abrir", lambda: self.open_file(path), "ghost"),
                                    ("Excluir", lambda: self.confirm_delete(path), "danger")):
            if text in ("Editar", "Fixar na tela", "Publicar link") and not still:
                continue
            if text == "Publicar link" and not share.enabled():
                continue
            button = Button(tr(text), style, Qt.AlignLeft)
            button.setMinimumWidth(150)
            button.clicked.connect(lambda _=False, run=action: (popover.close(), run()))
            popover.body.addWidget(button)
        popover.open_at(anchor)

    def toggle_picking(self):
        self.picking = not self.picking
        self.chosen = []
        self.refresh()

    def choose(self, path):
        if path in self.chosen:
            self.chosen.remove(path)
        else:
            self.chosen.append(path)
        self.show_places()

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

    def publish(self, path):
        image = QPixmap(str(path))
        if image.isNull():
            self.panel.notify(tr("Não consegui abrir esse print."), warning=True)
            return
        self.app.session.publish(image)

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
