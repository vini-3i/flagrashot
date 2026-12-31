from dataclasses import replace

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, QSize, Qt
from PySide6.QtGui import (QColor, QGuiApplication, QIcon, QKeySequence, QPainter, QPainterPath, QPen, QPixmap,
                           QShortcut)
from PySide6.QtWidgets import (QColorDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMenu,
                               QPushButton, QToolTip, QWidget)

from flagra.core import badges, resources
from flagra.core.i18n import tr
from flagra.services import compose, layout, ocr, qr, sensitive, share
from flagra.ui.hint import Hint
from flagra.ui.shapes import (COLORS, DEFAULT_WIDTH, MAX_WIDTH, MIN_WIDTH, SHAPE_NAMES, SHAPES, STAMPS,
                              TOOL_DETAILS, TOOLS, Shape, paint_all, paint_stamp, straight)
from flagra.ui.components.controls import BADGE_COLORS
from flagra.ui.theme import ACCENT, BLACK, RED, TOOLBAR_STYLE, WHITE, YELLOW

HANDLE = 8
LOUPE, ZOOM = 120, 8
WIDTHS = (("Fina", 2), ("Média", DEFAULT_WIDTH), ("Grossa", 8), ("Extra grossa", MAX_WIDTH))
FEATURE_OF = {"regua": "regua", "holofote": "holofote", "balao": "balao", "carimbo": "carimbo"}
TOOL_KEYS = {None: "V", "caneta": "P", "linha": "L", "seta": "S", "retangulo": "R", "marcador": "M",
             "texto": "T", "balao": "F", "numero": "N", "carimbo": "E", "tarja": "K", "borrar": "B",
             "regua": "G", "holofote": "H"}


def tool_icon(name):
    picture = QPixmap(str(resources.ASSETS / "tools" / f"{name}.png"))
    dark = QPixmap(picture)
    painter = QPainter(dark)
    painter.setCompositionMode(QPainter.CompositionMode_SourceIn)
    painter.fillRect(dark.rect(), QColor(BLACK))
    painter.end()
    icon = QIcon(picture)
    icon.addPixmap(dark, QIcon.Normal, QIcon.On)
    icon.addPixmap(dark, QIcon.Active, QIcon.On)
    return icon


class Overlay(QWidget):
    def __init__(self, session, screen, shot):
        super().__init__()
        self.session = session
        self.screen_of_shot = screen
        self.shot = shot
        self.selection = QRect()
        self.mode = None
        self.anchor = QPoint()
        self.original = QRect()
        self.tool = None
        self.color = QColor(COLORS[0][1])
        self.stroke = DEFAULT_WIDTH
        self.shapes = []
        self.editor = None
        self.history = []
        self.undone = []
        self.lost = None
        self.drawn = False
        self.editing = None
        self.picked = None
        self.before = []
        self.shape_kind = "retangulo"
        self.stamp_kind = "certo"
        self.cursor_shape = None
        self.balloon = None
        self.logo = None
        self.pointer = None
        self.reading = False
        self.closed = False
        self.searching = False
        self.gif_mode = False
        self.picking = False
        self.pixels = None
        self.frame_color = ""
        self.locked = False
        self.windows = []
        self.hovered = QRect()
        self.suggestions = []

        config = getattr(session, "config", None)
        if config:
            saved = QColor(config.get("cor"))
            self.color = saved if saved.isValid() else self.color
            self.stroke = max(MIN_WIDTH, min(MAX_WIDTH, config.get("espessura")))

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setGeometry(screen.geometry())
        self.setMouseTracking(True)
        self.setCursor(Qt.CrossCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self._build_toolbar()
        self._build_review()

        for keys, slot in (("Ctrl+C", self.copy), ("Return", self.accept), ("Enter", self.accept),
                           ("Ctrl+S", self.save), ("Ctrl+A", self.select_all),
                           ("Ctrl+Z", self.undo), ("Ctrl+Y", self.redo),
                           ("Ctrl+Shift+Z", self.redo), ("Ctrl+T", self.copy_text), ("Ctrl+Shift+T", self.review_text),
                           ("Ctrl+P", self.pin), ("Delete", self.delete_shape),
                           ("Backspace", self.delete_shape), ("C", self.copy_color), ("Esc", self.cancel)):
            QShortcut(QKeySequence(keys), self, activated=slot)
        if share.enabled():
            QShortcut(QKeySequence("Ctrl+L"), self, activated=self.publish)
        for ident, key in TOOL_KEYS.items():
            QShortcut(QKeySequence(key), self, activated=lambda i=ident: self.use_tool(i))

    def _build_toolbar(self):
        self.toolbar = QWidget(self)
        self.toolbar.setObjectName("toolbar")
        self.toolbar.setAttribute(Qt.WA_StyledBackground)
        self.toolbar.setCursor(Qt.ArrowCursor)
        self.toolbar.setStyleSheet(TOOLBAR_STYLE)
        layout = QGridLayout(self.toolbar)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(3)
        self.hint = Hint(self)
        items = []

        def add(title, detail, slot, icon=None, text="", name="", feature=""):
            button = QPushButton(text)
            button.setObjectName(name)
            config = getattr(self.session, "config", None)
            self.hint.attach(button, title, detail)
            self._seal(button, feature, title, detail)
            button.setFocusPolicy(Qt.NoFocus)
            button.clicked.connect(slot)
            if icon:
                button.setIcon(tool_icon(icon))
                button.setIconSize(QSize(20, 20))
            items.append(button)
            return button

        def keyed(detail, ident):
            return f"{detail} · {TOOL_KEYS[ident]}"

        def divide():
            line = QFrame()
            line.setObjectName("divider")
            line.setFixedSize(1, 22)
            items.append(line)

        self.move_button = add(tr("Mover ou apagar"),
                               keyed(tr("Clique num desenho e arraste, ou aperte Delete"), None),
                               lambda: self.choose_tool(None), icon="mover")
        self.move_button.setCheckable(True)
        self.move_button.setChecked(True)
        self.tool_buttons = {}
        for ident, tip in TOOLS:
            detail = keyed(tr(TOOL_DETAILS[ident]), ident)
            if ident == "retangulo":
                button = add(tr(tip), detail, lambda: self.choose_tool(self.shape_kind), icon=ident)
                self.shape_button = button
                self.arrow_button = add(tr("Formas"), tr("Escolher a forma"), self.show_shapes, icon="lista")
                self.arrow_button.setObjectName("arrow")
                self.arrow_button.setIconSize(QSize(12, 12))
                self.arrow_button.setStyleSheet("padding: 0px; min-width: 14px; max-width: 14px;")
            elif ident == "carimbo":
                button = add(tr(tip), detail, self.show_stamps, icon=ident)
            else:
                button = add(tr(tip), detail, lambda _=False, i=ident: self.choose_tool(i), icon=ident)
            button.setCheckable(True)
            self.tool_buttons[ident] = button
            if ident in FEATURE_OF:
                self._seal(button, FEATURE_OF[ident], tr(tip), detail)
        self.color_button = add(tr("Cor"), "", self.show_colors, feature="cores")
        self.color_button.setIconSize(QSize(20, 20))
        self._show_color()
        divide()
        add(tr("Desfazer"), "Ctrl+Z", self.undo, icon="desfazer")
        add(tr("Refazer"), "Ctrl+Y", self.redo, icon="refazer")
        divide()
        add(tr("Copiar texto"), tr("Lê o texto da imagem · Ctrl+T"), self.copy_text, icon="ler")
        add(tr("Gravar GIF"), tr("Grava esta área"), self.record, icon="gravar", feature="gif")
        if share.enabled():
            add(tr("Publicar link"), tr("Envia a imagem e copia o endereço · Ctrl+L"), self.publish, icon="link", feature="link")
        self.more_button = add(tr("Mais opções"), tr("Dados pessoais, QR Code, moldura, marca e outros"),
                               self.show_more, icon="mais")
        self.more_button.setCheckable(True)
        divide()
        add(tr("Copiar imagem"), tr("Ctrl+C ou Enter"), self.copy, text=tr("Copiar"), name="primary")
        add(tr("Salvar arquivo"), "Ctrl+S", self.save, text=tr("Salvar"), name="secondary")
        add(tr("Fechar"), "Esc", self.cancel, icon="fechar")
        self._place(layout, items, len(items))
        room = self.screen_of_shot.geometry().width() - 8
        if self.toolbar.sizeHint().width() > room:
            self._place(layout, items, (len(items) + 1) // 2)
        self.toolbar.hide()
        self._show_more_state()

    @staticmethod
    def _place(layout, items, per_row):
        for index, item in enumerate(items):
            layout.addWidget(item, index // per_row, index % per_row, Qt.AlignCenter)

    def _build_review(self):
        self.review = QWidget(self)
        self.review.setObjectName("toolbar")
        self.review.setAttribute(Qt.WA_StyledBackground)
        self.review.setCursor(Qt.ArrowCursor)
        self.review.setStyleSheet(TOOLBAR_STYLE)
        layout = QHBoxLayout(self.review)
        layout.setContentsMargins(14, 6, 6, 6)
        self.review_label = QLabel()
        self.review_label.setStyleSheet(f"color: {WHITE};")
        layout.addWidget(self.review_label)
        for text, name, slot in (("Cobrir marcados", "primary", self.confirm_review),
                                 ("Cancelar", "secondary", self.discard_review)):
            button = QPushButton(tr(text))
            button.setObjectName(name)
            button.setFocusPolicy(Qt.NoFocus)
            button.clicked.connect(slot)
            layout.addWidget(button)
        self.review.hide()


    def _show_review(self):
        chosen = sum(cover for _, cover in self.suggestions)
        self.review_label.setText(tr("{chosen} de {total} marcados. Clique num quadro para marcar ou desmarcar.")
                                  .format(chosen=chosen, total=len(self.suggestions)))
        self.review.adjustSize()
        self.review.move((self.width() - self.review.width()) // 2, 16)
        self.review.show()
        self.review.raise_()
        self.update()

    def confirm_review(self):
        for box, cover in self.suggestions:
            if cover:
                self.add_shape(Shape("tarja", QColor(self.color), [box.topLeft(), box.bottomRight()]))
        self.discard_review()

    def discard_review(self):
        self.suggestions = []
        self.review.hide()
        self.update()

    def accept(self):
        if self.suggestions:
            self.confirm_review()
        else:
            self.copy()


    def cropped(self):
        ratio = self.shot.devicePixelRatio()
        r = self.selection
        image = self.shot.copy(round(r.x() * ratio), round(r.y() * ratio),
                               round(r.width() * ratio), round(r.height() * ratio))
        image.setDevicePixelRatio(ratio)
        painter = QPainter(image)
        painter.translate(-r.x(), -r.y())
        paint_all(painter, self.shapes, r)
        painter.end()
        image.setDevicePixelRatio(1)
        return image

    def output(self):
        image = self.cropped()
        if self._mark():
            painter = QPainter(image)
            self._paint_mark(painter, QRectF(image.rect()))
            painter.end()
        return compose.framed(image, self.frame_color) if self.frame_color else image

    def _mark(self):
        config = getattr(self.session, "config", None)
        return bool(config) and config.get("marca")

    def _paint_mark(self, painter, area):
        config = self.session.config
        if self.logo is None:
            self.logo = QPixmap(config.get("marca_logo"))
        compose.watermark(painter, area, config.get("marca_texto"), self.logo, config.get("marca_canto"))

    def toggle_mark(self):
        config = self.session.config
        if not config.get("marca") and not (config.get("marca_texto") or config.get("marca_logo")):
            self._tell(tr("Escreva o texto ou escolha o logo em Ajustes, no painel."))
            return
        config.set("marca", not config.get("marca"))
        self._show_more_state()
        self.update()

    def copy(self):
        if self.editor:
            self.commit_text()
            return
        if self.selection.isEmpty() or self._still_searching():
            return
        self.confirm_review()
        self.remember_area()
        QGuiApplication.clipboard().setPixmap(self.output())
        self.session.close()
        self.session.copied()

    def save(self):
        self.commit_text()
        if not self.selection.isEmpty() and not self._still_searching():
            self.confirm_review()
            self.remember_area()
            self.session.save(self.output())

    def publish(self):
        self.commit_text()
        if not self.selection.isEmpty() and not self._still_searching():
            self.confirm_review()
            self.remember_area()
            self.session.publish(self.output())

    def remember_area(self):
        config = getattr(self.session, "config", None)
        if config and not self.locked:
            area = self.selection.translated(self.screen_of_shot.geometry().topLeft())
            config.set("ultima_area", f"{area.x()},{area.y()},{area.width()},{area.height()}")

    def add_cursor(self, pos):
        self.cursor_shape = Shape("ponteiro", QColor(self.color), [QPointF(pos)])
        self.reset_shapes()

    def reset_shapes(self):
        self.shapes = [self.cursor_shape] if self.cursor_shape else []

    def select_all(self):
        self.selection = self.rect()
        self.refresh()

    def remember(self, shapes=None):
        self.history.append(list(self.shapes if shapes is None else shapes))
        self.undone.clear()

    def add_shape(self, shape):
        self.remember()
        self.shapes.append(shape)
        self.picked = None

    def keep_drawings(self):
        self.drawn = any(shape is not self.cursor_shape for shape in self.shapes)
        if self.drawn:
            self.lost = QRect(self.selection), list(self.shapes), list(self.history), list(self.undone)

    def restore_drawings(self):
        self.selection, self.shapes, self.history, self.undone = self.lost
        self.lost = None
        self.picked = None

    def undo(self):
        if self.editing is not None:
            return
        if not self.history and self.lost and not self.mode:
            self.restore_drawings()
            self.refresh()
        elif self.history and not self.mode:
            self.undone.append(list(self.shapes))
            self.shapes = self.history.pop()
            self.picked = None
            self.update()

    def redo(self):
        if self.undone and not self.mode and self.editing is None:
            self.history.append(list(self.shapes))
            self.shapes = self.undone.pop()
            self.picked = None
            self.update()


    def shape_at(self, pos):
        point = QPointF(pos)
        for index in range(len(self.shapes) - 1, -1, -1):
            if self.shapes[index].hit(point):
                return index
        return None

    def delete_area(self):
        box = self.shapes[self.picked].area().boundingRect()
        center = QPointF(min(box.right() + 10, self.width() - 11), max(box.top() - 10, 11))
        return QRectF(center - QPointF(10, 10), center + QPointF(10, 10))

    def delete_shape(self):
        if self.picked is None or self.mode:
            return
        self.remember()
        del self.shapes[self.picked]
        self.picked = None
        self.update()

    def pin(self):
        self.commit_text()
        if not self.selection.isEmpty() and not self._still_searching():
            self.confirm_review()
            image = self.output()
            image.setDevicePixelRatio(self.shot.devicePixelRatio())
            self.session.pin(image, self.mapToGlobal(self.selection.topLeft()))

    def record(self):
        self.commit_text()
        if not self.selection.isEmpty():
            self.session.record(self, QRect(self.selection))

    def copy_text(self):
        self._read(self._copy_lines)

    def review_text(self):
        self._read(lambda lines, area: self._copy_lines(lines, area, review=True))

    def read_qr(self):
        self.commit_text()
        if self.selection.isEmpty() or self._still_searching():
            return
        found = qr.read(self.cropped())
        if not found:
            self._tell(tr("Não achei QR Code nessa área."))
            return
        text = "\n".join(found)
        QGuiApplication.clipboard().setText(text)  # só copia, não abre o link
        self.session.close()
        self.session.notify(tr("QR copiado: {text}").format(text=text[:120]))

    def redact_sensitive(self):
        self._read(self._cover_readings, closely=True)
        self.searching = self.reading

    def _still_searching(self):
        if self.searching:
            self._tell(tr("Ainda procurando dados. Espere um instante."))
        return self.searching

    def _read(self, then, closely=False):
        self.commit_text()
        if self.selection.isEmpty() or self.reading:
            return
        self.reading = True
        self.setCursor(Qt.WaitCursor)
        area = QRect(self.selection)

        def finished(lines, error):
            if self.closed:
                return
            self.reading = self.searching = False
            self.setCursor(Qt.CrossCursor)
            if error:
                self._tell(error)
            else:
                then(lines, area)

        (ocr.read_closely if closely else ocr.read)(self.cropped(), finished)

    def _tell(self, message):
        QToolTip.showText(self.toolbar.mapToGlobal(QPoint(0, 0)), message, self)

    def _copy_lines(self, lines, _area, review=False):
        text = layout.to_text(lines)
        if not text:
            self._tell(tr("Não achei texto nessa área."))
            return
        image = self.cropped()
        self.session.close()
        if review:
            self.session.review_text(image, text)
            return
        QGuiApplication.clipboard().setText(text)
        self.session.notify(tr("Texto copiado. Clique aqui para conferir ou corrigir."),
                            on_click=lambda: self.session.review_text(image, text))

    def _cover_readings(self, readings, area):
        boxes = []
        for lines in readings:
            for box in self._sensitive_boxes(lines, area):
                same = next((known for known in boxes if known.intersects(box)), None)
                if same is None:
                    boxes.append(box)
                else:
                    boxes[boxes.index(same)] = same.united(box)
        if not boxes:
            self._tell(tr("Não achei dados pessoais, mas confira você também."))
            return
        self.suggestions = [[box, True] for box in boxes]
        self._show_review()

    def _sensitive_boxes(self, lines, area):
        ratio = self.shot.devicePixelRatio()
        boxes, label_above = [], False
        for line in lines:
            words = [word for word, _ in line]
            hits = list(range(len(words))) if label_above else sensitive.find(words)
            label_above = sensitive.is_label(words)
            if not hits:
                continue
            box = line[hits[0]][1]
            for index in hits[1:]:
                box = box.united(line[index][1])
            corners = [QPointF(area.topLeft()) + point / ratio
                       for point in (box.topLeft(), box.bottomRight())]
            margin = QPointF(2, 2)
            boxes.append(QRectF(corners[0] - margin, corners[1] + margin))
        return boxes

    def closeEvent(self, event):
        self.closed = True
        super().closeEvent(event)

    def cancel(self):
        if self.editor:
            self.commit_text(keep=False)
        elif self.suggestions:
            self.discard_review()
        elif self.picking:
            self.toggle_picking()
        else:
            self.session.close()

    def toggle_picking(self):
        self.commit_text()
        self.picking = not self.picking
        self._show_more_state()
        self.setCursor(Qt.CrossCursor)
        self.update()

    def color_at(self, pos):
        if self.pixels is None:
            self.pixels = self.shot.toImage()
        ratio = self.shot.devicePixelRatio()
        x = max(0, min(int(pos.x() * ratio), self.pixels.width() - 1))
        y = max(0, min(int(pos.y() * ratio), self.pixels.height() - 1))
        return self.pixels.pixelColor(x, y).name().upper()

    def copy_color(self, pos=None):
        pos = pos or self.pointer
        if pos is None or self._still_searching():
            return
        code = self.color_at(pos)
        QGuiApplication.clipboard().setText(code)
        self.session.close()
        self.session.notify(tr("Cor {code} copiada.").format(code=code))

    def use_tool(self, ident):
        if self.selection.isEmpty():
            return
        if ident is None:
            self.tool = ""
            self.choose_tool(None)
        elif ident == "retangulo":
            if self.tool != self.shape_kind:
                self.choose_tool(self.shape_kind)
        elif self.tool != ident:
            self.choose_tool(ident)

    def stamp_menu(self):
        menu = QMenu(self)
        for ident, name, _ in STAMPS:
            picture = QPixmap(48, 48)
            picture.fill(Qt.transparent)
            painter = QPainter(picture)
            painter.setRenderHint(QPainter.Antialiasing)
            paint_stamp(painter, ident, QPointF(24, 24), 20)
            painter.end()
            action = menu.addAction(QIcon(picture), tr(name))
            action.triggered.connect(lambda _=False, i=ident: self.choose_stamp(i))
        return menu

    def show_stamps(self):
        self.commit_text()
        button = self.tool_buttons["carimbo"]
        button.setChecked(self.tool == "carimbo")
        self.stamp_menu().popup(button.mapToGlobal(QPoint(0, button.height() + 4)))

    def choose_stamp(self, ident):
        self.stamp_kind = ident
        if self.tool != "carimbo":
            self.choose_tool("carimbo")

    def more_menu(self):
        menu = QMenu(self)
        config = getattr(self.session, "config", None)

        def add(text, slot, icon, feature="", checked=None):
            kind = badges.badge(config, feature) if config and feature else None
            name, _, keys = text.partition("\t")
            label = f"{name}   ·  {tr(kind)}" if kind else name
            label = f"{label}\t{keys}" if keys else label
            picture = QIcon(str(resources.ASSETS / "tools" / f"{icon}.png"))
            action = menu.addAction(picture, label)
            if checked is not None:
                action.setCheckable(True)
                action.setChecked(checked)
            action.triggered.connect(lambda _=False: slot())
            return action

        add(tr("Procurar dados para cobrir"), self.redact_sensitive, "ocultar", "dados")
        add(tr("Conferir o texto") + "\tCtrl+Shift+T", self.review_text, "ler", "texto")
        add(tr("Ler QR Code"), self.read_qr, "qr", "qr")
        add(tr("Conta-gotas") + "\tC", self.toggle_picking, "conta_gotas", "conta_gotas", checked=self.picking)
        add(tr("Fixar na tela") + "\tCtrl+P", self.pin, "fixar")
        menu.addSeparator()
        frames = self.frame_menu()
        frames.setTitle(tr("Moldura para postar"))
        frames.setIcon(QIcon(str(resources.ASSETS / "tools" / "moldura.png")))
        menu.addMenu(frames)
        if config:
            add(tr("Marca d'água"), self.toggle_mark, "marca", "marca", checked=config.get("marca"))
        return menu

    def show_more(self):
        self.commit_text()
        self._show_more_state()
        below = self.more_button.mapToGlobal(QPoint(0, self.more_button.height() + 4))
        self.more_menu().popup(below)

    def _show_more_state(self):
        self.more_button.setChecked(bool(self.picking or self.frame_color or self._mark()))

    def choose_tool(self, ident):
        self.commit_text()
        self.picking = False
        self._show_more_state()
        self.tool = None if self.tool == ident else ident
        self.picked = None
        for name, button in self.tool_buttons.items():
            button.setChecked(name == self.tool)
        self.shape_button.setChecked(self.tool in SHAPE_NAMES)
        self.move_button.setChecked(self.tool is None)
        self.update()

    def shape_menu(self):
        menu = QMenu(self)
        for ident, name in SHAPES:
            icon = QIcon(str(resources.ASSETS / "tools" / f"{ident}.png"))
            action = menu.addAction(icon, tr(name))
            action.triggered.connect(lambda _=False, i=ident: self.choose_shape(i))
        return menu

    def show_shapes(self):
        self.commit_text()
        below = self.arrow_button.mapToGlobal(QPoint(0, self.arrow_button.height() + 4))
        self.shape_menu().popup(below)

    def choose_shape(self, ident):
        self.shape_kind = ident
        self.shape_button.setIcon(tool_icon(ident))
        self.hint.attach(self.shape_button, tr(SHAPE_NAMES[ident]), tr(TOOL_DETAILS[ident]))
        if self.tool != ident:
            self.choose_tool(ident)

    @staticmethod
    def _swatch(color):
        pixmap = QPixmap(40, 40)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor(255, 255, 255, 60), 3))
        painter.setBrush(QColor(color))
        painter.drawEllipse(4, 4, 32, 32)
        painter.end()
        return QIcon(pixmap)

    def color_menu(self):
        menu = QMenu(self)
        for name, value in COLORS:
            action = menu.addAction(self._swatch(value), tr(name))
            action.triggered.connect(lambda _=False, v=value: self.choose_color(v))
        menu.addAction(tr("Outra cor...")).triggered.connect(lambda _=False: self.pick_custom_color())
        menu.addSeparator()
        for name, value in WIDTHS:
            action = menu.addAction(tr(name))
            action.setCheckable(True)
            action.setChecked(value == self.stroke)
            action.triggered.connect(lambda _=False, v=value: self.choose_width(v))
        return menu

    def show_colors(self):
        self.commit_text()
        below = self.color_button.mapToGlobal(QPoint(0, self.color_button.height() + 4))
        self.color_menu().popup(below)

    def choose_color(self, value):
        self.color = QColor(value)
        self._show_color()
        self._remember_style()
        self._restyle(color=QColor(value))

    def choose_width(self, value):
        self.stroke = value
        self._remember_style()
        self._restyle(width=value)

    def _restyle(self, **changes):
        if self.picked is None or self.mode:
            return
        self.remember()
        self.shapes[self.picked] = replace(self.shapes[self.picked], **changes)
        self.update()

    def _remember_style(self):
        config = getattr(self.session, "config", None)
        if config:
            config.set("cor", self.color.name())
            config.set("espessura", self.stroke)

    def pick_custom_color(self):
        dialog = QColorDialog(self.color, self)
        dialog.setWindowTitle(tr("Outra cor"))
        dialog.setOption(QColorDialog.DontUseNativeDialog)
        dialog.colorSelected.connect(lambda color: self.choose_color(color.name()))
        dialog.setAttribute(Qt.WA_DeleteOnClose)
        dialog.open()

    def frame_menu(self):
        menu = QMenu(self)
        for name, value in (("Sem moldura", ""), *compose.FRAMES):
            action = menu.addAction(tr(name))
            if value:
                action.setIcon(self._swatch(value))
            action.setCheckable(True)
            action.setChecked(value == self.frame_color)
            action.triggered.connect(lambda _=False, v=value: self.choose_frame(v))
        return menu

    def choose_frame(self, value):
        self.frame_color = value
        self._show_more_state()

    def _seal(self, button, feature, title, detail):
        config = getattr(self.session, "config", None)
        kind = badges.badge(config, feature) if config else None
        if kind:
            dot = QLabel(button)
            dot.setAttribute(Qt.WA_TransparentForMouseEvents)
            dot.setStyleSheet(f"background: {BADGE_COLORS[kind][0]}; border-radius: 4px;")
            dot.setGeometry(22, 2, 8, 8)
            self.hint.attach(button, f"{title} · {tr(kind)}", detail)

    def _show_color(self):
        self.color_button.setIcon(self._swatch(self.color.name()))
        name = next((tr(n) for n, value in COLORS if QColor(value) == self.color), self.color.name().upper())
        self.hint.attach(self.color_button, tr("Cor: {name}").format(name=name),
                         tr("A rodinha do mouse muda a espessura"))

    def start_text(self, pos, text="", color=None, stroke=None):
        color, stroke = color or self.color, stroke or self.stroke
        self.editor = QLineEdit(text, self)
        self.editor.setPlaceholderText(tr("Escreva e dê Enter"))
        self.editor.setStyleSheet(f"background: rgba(0, 0, 0, 150); color: {color.name()};"
                                  f"border: 1px dashed white; border-radius: 4px; padding: 0px 2px;"
                                  f"font: bold {12 + stroke * 2}px;")
        self.editor.setProperty("position", pos)
        height = 24 + stroke * 2
        self.editor.setGeometry(max(0, min(pos.x(), self.width() - 260)),
                                max(0, min(pos.y(), self.height() - height)), 260, height)
        self.editor.returnPressed.connect(self.commit_text)
        self.editor.show()
        self.editor.setFocus()

    def edit_text(self, index):
        shape = self.shapes[index]
        pos = shape.points[0] if shape.tool == "texto" else shape.points[-1] - QPointF(100, 16)
        self.start_text(pos.toPoint(), shape.text, shape.color, shape.width)
        self.editing = index
        self.editor.selectAll()
        self.update()

    def _finish_edit(self, text):
        shape = self.shapes[self.editing]
        if text == shape.text:
            return
        self.remember()
        if text:
            self.shapes[self.editing] = replace(shape, text=text)
        else:
            del self.shapes[self.editing]
            self.picked = None

    def commit_text(self, keep=True):
        if not self.editor:
            return
        text = self.editor.text().strip()
        balloon, self.balloon = self.balloon, None
        if self.editing is not None:
            if keep:
                self._finish_edit(text)
            self.editing = None
        elif keep and text:
            pos = QPointF(self.editor.property("position"))
            if balloon:
                self.add_shape(Shape("balao", QColor(self.color), list(balloon), text, self.stroke))
            else:
                self.add_shape(Shape("texto", QColor(self.color), [pos], text, self.stroke))
        self.editor.hide()
        self.editor.deleteLater()
        self.editor = None
        self.setFocus()
        self.update()


    def edges_at(self, pos):
        r = self.selection
        if r.isEmpty() or not r.adjusted(-HANDLE, -HANDLE, HANDLE, HANDLE).contains(pos):
            return ""
        edges = ""
        if abs(pos.y() - r.top()) <= HANDLE:
            edges += "t"
        elif abs(pos.y() - r.bottom()) <= HANDLE:
            edges += "b"
        if abs(pos.x() - r.left()) <= HANDLE:
            edges += "l"
        elif abs(pos.x() - r.right()) <= HANDLE:
            edges += "r"
        return edges

    def update_cursor(self, pos):
        shapes = {"tl": Qt.SizeFDiagCursor, "br": Qt.SizeFDiagCursor,
                  "tr": Qt.SizeBDiagCursor, "bl": Qt.SizeBDiagCursor,
                  "t": Qt.SizeVerCursor, "b": Qt.SizeVerCursor,
                  "l": Qt.SizeHorCursor, "r": Qt.SizeHorCursor}
        edges = self.edges_at(pos)
        if edges:
            self.setCursor(shapes[edges])
        elif not self.tool and self.picked is not None and self.delete_area().contains(QPointF(pos)):
            self.setCursor(Qt.PointingHandCursor)
        elif not self.tool and self.selection.contains(pos):
            self.setCursor(Qt.OpenHandCursor if self.shape_at(pos) is not None else Qt.SizeAllCursor)
        else:
            self.setCursor(Qt.CrossCursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            self.session.close()
            return
        if event.button() != Qt.LeftButton:
            return
        pos = event.position().toPoint()
        if self.picking:
            self.copy_color(pos)
            return
        if self.locked and not self.selection.contains(pos):
            return
        self.commit_text()
        for suggestion in self.suggestions:
            if suggestion[0].contains(QPointF(pos)):
                suggestion[1] = not suggestion[1]
                self._show_review()
                return
        self.anchor = pos
        self.original = QRect(self.selection)
        if not self.tool and self.picked is not None and self.delete_area().contains(QPointF(pos)):
            self.delete_shape()
            return
        edges = "" if self.locked else self.edges_at(pos)
        hit = self.shape_at(pos) if not self.tool and not edges and self.selection.contains(pos) else None
        self.picked = hit
        if hit is not None:
            self.mode = "shape"
            self.before = list(self.shapes)
        elif edges:
            self.mode = edges
        elif self.tool and self.selection.contains(pos):
            if self.tool == "texto":
                self.start_text(pos)
                return
            if self.tool == "carimbo":
                self.add_shape(Shape("carimbo", QColor(self.color), [QPointF(pos)], self.stamp_kind,
                                     self.stroke))
                self.update()
                return
            if self.tool == "numero":
                number = 1 + max((int(shape.text) for shape in self.shapes if shape.tool == "numero"), default=0)
                self.add_shape(Shape("numero", QColor(self.color), [QPointF(pos)], str(number),
                                     self.stroke))
                self.update()
                return
            self.mode = "draw"
            self.add_shape(Shape(self.tool, QColor(self.color), [QPointF(pos)], width=self.stroke,
                                 source=self.shot))
        elif self.selection.contains(pos):
            self.mode = None if self.locked else "move"
        else:
            self.mode = "new"
            self.keep_drawings()
            self.selection = QRect()
            self.reset_shapes()
            self.history.clear()
            self.undone.clear()
            self.discard_review()
            self.session.clear_others(self)
        self.refresh()

    def mouseMoveEvent(self, event):
        pos = event.position().toPoint()
        self.pointer = pos
        if self.picking:
            self.setCursor(Qt.CrossCursor)
            self.update()
            return
        if self.mode is None:
            self.update_cursor(pos)
            if self.selection.isEmpty():
                self.hovered = next((box for box in self.windows if box.contains(pos)), QRect())
                self.update()
            return
        delta = pos - self.anchor
        if self.mode == "draw":
            point = QPointF(pos)
            if event.modifiers() & Qt.ShiftModifier:
                point = straight(self.tool, self.shapes[-1].points[0], point)
            self.shapes[-1].drag_to(point)
        elif self.mode == "shape":
            self.shapes[self.picked] = self.before[self.picked].moved(QPointF(delta))
        elif self.mode == "new":
            a, b = self.anchor, pos
            self.selection = QRect(min(a.x(), b.x()), min(a.y(), b.y()),
                                   abs(a.x() - b.x()), abs(a.y() - b.y())) & self.rect()
        elif self.mode == "move":
            r = self.original.translated(delta)
            r.moveLeft(max(0, min(r.left(), self.width() - r.width())))
            r.moveTop(max(0, min(r.top(), self.height() - r.height())))
            self.selection = r
        else:
            r = QRect(self.original)
            if "l" in self.mode:
                r.setLeft(r.left() + delta.x())
            if "r" in self.mode:
                r.setRight(r.right() + delta.x())
            if "t" in self.mode:
                r.setTop(r.top() + delta.y())
            if "b" in self.mode:
                r.setBottom(r.bottom() + delta.y())
            self.selection = r.normalized() & self.rect()
        self.refresh()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.LeftButton:
            return
        dragged = self.mode is not None
        if self.mode == "draw" and self.shapes[-1].tool == "balao":
            self._ask_balloon(event.position().toPoint())
        elif self.mode == "draw" and len(self.shapes[-1].points) < 2:
            self.shapes.pop()
            self.history.pop()
        elif self.mode == "shape" and self.shapes[self.picked].points != self.before[self.picked].points:
            self.remember(self.before)
        clicked = self.mode == "new" and (event.position().toPoint() - self.anchor).manhattanLength() < 5
        self.mode = None
        if clicked and self.drawn:
            # um clique fora não joga os desenhos fora
            self.restore_drawings()
        elif clicked and not self.hovered.isEmpty():
            self.selection = QRect(self.hovered)
        elif self.selection.width() < 3 or self.selection.height() < 3:
            self.selection = QRect()
        self.refresh()
        self.update_cursor(event.position().toPoint())
        if self.gif_mode and dragged and not self.selection.isEmpty():
            self.record()

    def _ask_balloon(self, pos):
        draft = self.shapes.pop()
        self.history.pop()
        tip, center = draft.points[0], draft.points[-1]
        if (center - tip).manhattanLength() < 12:
            center = tip + QPointF(70, -55)
        self.start_text(center.toPoint() - QPoint(100, 16))
        self.balloon = (tip, center)

    def leaveEvent(self, _event):
        self.pointer = None
        self.update()

    def mouseDoubleClickEvent(self, event):
        pos = event.position().toPoint()
        if self.tool or not self.selection.contains(pos):
            return
        index = self.shape_at(pos)
        if index is None:
            self.copy()
        elif self.shapes[index].tool in ("texto", "balao"):
            self.edit_text(index)


    def keyPressEvent(self, event):
        moves = {Qt.Key_Left: (-1, 0), Qt.Key_Right: (1, 0),
                 Qt.Key_Up: (0, -1), Qt.Key_Down: (0, 1)}
        if event.key() not in moves or self.selection.isEmpty() or self.editor:
            super().keyPressEvent(event)
            return
        step = 10 if event.modifiers() & Qt.ShiftModifier else 1
        dx, dy = moves[event.key()]
        if self.picked is not None:
            self.remember()
            self.shapes[self.picked] = self.shapes[self.picked].moved(QPointF(dx * step, dy * step))
            self.update()
            return
        if self.locked:
            return
        r = self.selection.translated(dx * step, dy * step)
        r.moveLeft(max(0, min(r.left(), self.width() - r.width())))
        r.moveTop(max(0, min(r.top(), self.height() - r.height())))
        self.selection = r
        self.refresh()

    def wheelEvent(self, event):
        if (not self.tool and self.picked is None) or not event.angleDelta().y():
            return
        step = 1 if event.angleDelta().y() > 0 else -1
        self.choose_width(max(MIN_WIDTH, min(MAX_WIDTH, self.stroke + step)))
        QToolTip.showText(event.globalPosition().toPoint(), tr("Espessura {stroke}").format(stroke=self.stroke), self)


    def refresh(self):
        r = self.selection
        if r.isEmpty() or self.mode not in (None, "draw", "shape"):
            self.toolbar.hide()
        else:
            self.toolbar.adjustSize()
            w, h = self.toolbar.width(), self.toolbar.height()
            x = max(0, min(r.right() - w + 1, self.width() - w))
            y = r.bottom() + 8
            if y + h > self.height():
                y = r.top() - h - 8
                if y < 0:
                    y = r.bottom() - h - 8
            self.toolbar.move(x, max(0, y))
            self.toolbar.show()
        self.update()

    def _real(self, box):
        ratio = self.shot.devicePixelRatio()
        return QRectF(box.x() * ratio, box.y() * ratio, box.width() * ratio, box.height() * ratio)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.shot)
        shade = QColor(17, 17, 17, 130)
        r = self.selection
        if r.isEmpty():
            painter.fillRect(self.rect(), shade)
            if not self.hovered.isEmpty() and self.pointer is not None:
                painter.drawPixmap(QRectF(self.hovered), self.shot, self._real(self.hovered))
                painter.setPen(QPen(ACCENT, 3))
                painter.drawRect(self.hovered.adjusted(1, 1, -2, -2))
            self._paint_hint(painter)
            self._paint_loupe(painter)
            return
        w, h = self.width(), self.height()
        x, y, rw, rh = r.x(), r.y(), r.width(), r.height()
        painter.fillRect(0, 0, w, y, shade)
        painter.fillRect(0, y + rh, w, h - y - rh, shade)
        painter.fillRect(0, y, x, rh, shade)
        painter.fillRect(x + rw, y, w - x - rw, rh, shade)

        painter.save()
        painter.setClipRect(r)
        shown = [shape for index, shape in enumerate(self.shapes) if index != self.editing]
        paint_all(painter, shown, r)
        if self._mark():
            self._paint_mark(painter, QRectF(r))
        painter.restore()
        for box, cover in self.suggestions:
            painter.setPen(QPen(QColor(RED if cover else WHITE), 2, Qt.SolidLine if cover else Qt.DashLine))
            painter.setBrush(QColor(225, 6, 0, 70) if cover else Qt.NoBrush)
            painter.drawRect(box)
        painter.setBrush(Qt.NoBrush)

        painter.setPen(QPen(ACCENT, 1))
        painter.drawRect(r.adjusted(0, 0, -1, -1))
        painter.setBrush(QColor(WHITE))
        painter.setPen(QPen(ACCENT, 2))
        for px in (r.left(), r.center().x(), r.right()):
            for py in (r.top(), r.center().y(), r.bottom()):
                if px != r.center().x() or py != r.center().y():
                    painter.drawRect(px - 3, py - 3, 6, 6)

        if self.picked is not None:
            self._paint_picked(painter)

        ratio = self.shot.devicePixelRatio()
        label = f"{round(rw * ratio)} × {round(rh * ratio)}"
        box = painter.fontMetrics().boundingRect(label).adjusted(-10, -4, 10, 4)
        box.moveBottomLeft(QPoint(x, y - 8 if y > 34 else y + box.height() + 8))
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(BLACK))
        painter.drawRoundedRect(box, box.height() / 2, box.height() / 2)
        painter.setPen(QColor(WHITE))
        painter.drawText(box, Qt.AlignCenter, label)
        if self.picking or self.mode not in (None, "move", "draw", "shape"):
            self._paint_loupe(painter)

    def _paint_picked(self, painter):
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(Qt.NoBrush)
        frame = self.shapes[self.picked].area().boundingRect().adjusted(-4, -4, 4, 4)
        for pen in (QPen(QColor(BLACK), 1), QPen(QColor(WHITE), 1, Qt.DashLine)):
            painter.setPen(pen)
            painter.drawRect(frame)
        button = self.delete_area()
        painter.setPen(QPen(QColor(WHITE), 1.5))
        painter.setBrush(QColor(RED))
        painter.drawEllipse(button)
        painter.setPen(QPen(QColor(WHITE), 2, Qt.SolidLine, Qt.RoundCap))
        cross = button.adjusted(6.5, 6.5, -6.5, -6.5)
        painter.drawLine(cross.topLeft(), cross.bottomRight())
        painter.drawLine(cross.topRight(), cross.bottomLeft())
        painter.restore()

    def _paint_loupe(self, painter):
        if self.pointer is None:
            return
        ratio = self.shot.devicePixelRatio()
        side = LOUPE / ZOOM * ratio
        source = QRectF(self.pointer.x() * ratio - side / 2, self.pointer.y() * ratio - side / 2,
                        side, side)
        x, y = self.pointer.x() + 20, self.pointer.y() + 20
        if x + LOUPE > self.width():
            x = self.pointer.x() - 20 - LOUPE
        if y + LOUPE > self.height():
            y = self.pointer.y() - 20 - LOUPE
        box = QRectF(x, y, LOUPE, LOUPE)
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        glass = QPainterPath()
        glass.addRoundedRect(box, 16, 16)
        painter.setClipPath(glass)
        painter.fillRect(box, QColor(BLACK))
        painter.drawPixmap(box, self.shot, source)
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(ACCENT, 1))
        middle = box.center()
        painter.drawLine(QPointF(box.left(), middle.y()), QPointF(box.right(), middle.y()))
        painter.drawLine(QPointF(middle.x(), box.top()), QPointF(middle.x(), box.bottom()))
        if self.picking:
            tag = QRectF(box.left(), box.bottom() - 22, box.width(), 22)
            painter.fillRect(tag, QColor(BLACK))
            painter.setPen(QColor(WHITE))
            painter.drawText(tag, Qt.AlignCenter, self.color_at(self.pointer))
        painter.setClipping(False)
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor(BLACK), 3))
        painter.drawRoundedRect(box, 16, 16)
        painter.restore()

    def _paint_hint(self, painter):
        message = (tr("Arraste a área do GIF. A gravação começa em seguida e Esc sai.") if self.gif_mode
                   else tr("Arraste uma área ou clique numa janela. Ctrl+A pega a tela toda e Esc sai."))
        box = painter.fontMetrics().boundingRect(message).adjusted(-22, -11, 22, 11)
        box.moveCenter(QPoint(self.width() // 2, 44))
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(YELLOW))
        painter.drawRoundedRect(box, box.height() / 2, box.height() / 2)
        painter.setPen(QColor(BLACK))
        painter.drawText(box, Qt.AlignCenter, message)
