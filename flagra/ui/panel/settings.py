from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication, QPixmap
from PySide6.QtWidgets import (QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
                               QScrollArea, QStackedWidget, QVBoxLayout, QWidget)
from shiboken6 import isValid

from flagra import APP_NAME, VERSION
from flagra.core import badges, errors, hotkeys, i18n
from flagra.core.config import FORMATS, GIF_HOTKEYS, HOTKEYS
from flagra.core.i18n import LANGUAGES, tr
from flagra.services import backup, cleanup, favorites, notifications, share, startup, storage
from flagra.ui import theme
from flagra.ui.components.controls import Badge, Button, Card, Dropdown, Segmented, Switch
from flagra.ui.components.hotkey_picker import HotkeyPicker, KeyCapture
from flagra.ui.components.overlays import Modal
from flagra.ui.panel.shortcuts import shortcut_grid

CORNER_LABELS = {"inferior-direito": "Embaixo, à direita", "inferior-esquerdo": "Embaixo, à esquerda",
                 "superior-direito": "Em cima, à direita", "superior-esquerdo": "Em cima, à esquerda"}
CLEANUP_LABELS = {"nunca": "Nunca", "7": "Após 7 dias", "30": "Após 30 dias", "90": "Após 90 dias"}

SECTIONS = (
    ("captura", "Captura", "O que acontece quando você aperta o atalho."),
    ("arquivos", "Arquivos", "Onde os prints ficam e por quanto tempo."),
    ("gif", "GIF", "Gravação de um trecho da tela."),
    ("links", "Links", "Imagens que você publicou. Quem tem o link consegue ver."),
    ("marca", "Marca d'água", "Assinatura que vai no canto dos prints."),
    ("avisos", "Notificações", "Os avisos do Windows e o som deles."),
    ("geral", "Geral", "Idioma, início com o Windows e atualizações."),
    ("atalhos", "Atalhos", "Teclas que funcionam durante a captura."),
    ("sobre", "Sobre", "Versão, cópia dos ajustes e ajuda."),
)

CHECKED_LINKS = 20

SWITCHES = (
    ("verificar_atualizacoes", "Procurar versões novas", "Consulta o GitHub de vez em quando"),
    ("atualizar_sozinho", "Instalar versões novas sozinho", "Só quando o app está parado"),
)


def row(card, text, description, control, seal=None):
    if card.body.count():
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet(f"background: {theme.BORDER};")
        card.body.addWidget(line)
    holder = QHBoxLayout()
    holder.setSpacing(14)
    names = QVBoxLayout()
    names.setSpacing(1)
    title = QLabel(tr(text))
    title.setObjectName("title")
    hint = QLabel(tr(description) if description else "")
    hint.setObjectName("muted")
    hint.setWordWrap(True)
    head = QHBoxLayout()
    head.addWidget(title)
    if seal:
        head.addSpacing(8)
        head.addWidget(Badge.of(seal))
    head.addStretch()
    names.addLayout(head)
    names.addWidget(hint)
    holder.addLayout(names, 1)
    holder.addWidget(control, alignment=Qt.AlignVCenter)
    card.body.addLayout(holder)
    return hint


def side_by_side(*widgets):
    box = QWidget()
    layout = QHBoxLayout(box)
    layout.setContentsMargins(0, 0, 0, 0)
    for widget in widgets:
        layout.addWidget(widget)
    return box


def button(text, slot, style="plain"):
    widget = Button(tr(text), style)
    widget.clicked.connect(lambda _=False: slot())
    return widget


class SettingsPage(QWidget):
    def __init__(self, app, panel):
        super().__init__()
        self.app = app
        self.panel = panel
        self.switches = {}
        self.current = "captura"

        layout = QVBoxLayout(self)
        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

        self.tabs = {}
        columns = {}
        for key, name, detail in SECTIONS:
            tab = Button(tr(name), "ghost", Qt.AlignLeft)
            tab.setFixedHeight(31)
            tab.clicked.connect(lambda _=False, k=key: self.show_section(k))
            tab.setVisible(key != "links" or share.enabled())
            self.tabs[key] = tab
            columns[key] = self._page(name, detail)

        builders = {"captura": self._capture, "arquivos": self._files, "gif": self._gif, "links": self._links, "marca": self._mark,
                    "avisos": self._alerts, "geral": self._general, "atalhos": self._shortcuts,
                    "sobre": self._about}
        for key, column in columns.items():
            builders[key](column)
            column.addStretch()
        self.show_section(self.current)
        self.refresh()


    def _page(self, name, detail):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        column = QVBoxLayout(content)
        column.setContentsMargins(0, 0, 10, 12)
        column.setSpacing(12)
        scroll.setWidget(content)
        heading = QLabel(tr(name))
        heading.setObjectName("heading")
        text = QLabel(tr(detail))
        text.setObjectName("muted")
        text.setWordWrap(True)
        column.addWidget(heading)
        column.addWidget(text)
        self.stack.addWidget(scroll)
        return column

    def _card(self, column, name=""):
        if name:
            heading = QLabel(tr(name))
            heading.setObjectName("section")
            column.addWidget(heading)
        card = Card()
        card.body.setContentsMargins(20, 16, 20, 16)
        card.body.setSpacing(14)
        column.addWidget(card)
        return card

    def _switch_row(self, card, key, text, description, seal=""):
        config = self.app.config
        switch = Switch(config.get(key))
        switch.toggled.connect(lambda on: self.save(key, on))
        row(card, text, description, switch, badges.badge(config, seal) if seal else None)
        self.switches[key] = switch

    def _capture(self, column):
        config = self.app.config
        card = self._card(column)
        self.hotkey = HotkeyPicker(HOTKEYS, config.get("atalho"))
        self.hotkey.changed.connect(self.change_hotkey)
        self.hotkey.other.connect(lambda: self.pick_key(self.change_hotkey))
        row(card, "Atalho", "A tecla que abre a captura", self.hotkey, badges.badge(config, "atalho_livre"))
        self._switch_row(card, "ponteiro", "Mostrar o ponteiro do mouse",
                         "Entra no print e dá para mover ou apagar", "ponteiro")
        self._switch_row(card, "copiar_ao_salvar", "Copiar também ao salvar",
                         "Salvou, já dá para colar na conversa", "copiar_salvar")
        row(card, "Repetir a última área", "Fotografa de novo o mesmo pedaço da tela",
            button("Repetir agora", self.repeat_area), badges.badge(config, "ultima_area"))

    def _files(self, column):
        config = self.app.config
        card = self._card(column, "Salvar")
        self.folder_hint = row(card, "Onde salvar", "",
                               side_by_side(button("Abrir pasta", self.app.open_folder),
                                            button("Escolher pasta", self.choose_folder)))
        self.format = Segmented(FORMATS, config.get("formato"), label=str.upper)
        self.format.changed.connect(lambda value: self.save("formato", value))
        row(card, "Formato", "PNG é mais nítido, JPG é menor", self.format)
        self._switch_row(card, "salvar_direto", "Salvar sem perguntar o nome",
                         "O arquivo ganha a data e a hora")

        card = self._card(column, "Espaço")
        self.usage = row(card, "Prints guardados", "", button("Atualizar", self.refresh))
        self.cleanup = Dropdown(CLEANUP_LABELS, config.get("limpeza"),
                                label=lambda choice: tr(CLEANUP_LABELS[choice]))
        self.cleanup.changed.connect(self.change_cleanup)
        row(card, "Apagar prints antigos", "Vão para a Lixeira. Só os que o app criou",
            self.cleanup, badges.badge(config, "limpeza"))

    def _gif(self, column):
        config = self.app.config
        card = self._card(column)
        self.gif_hotkey = HotkeyPicker(GIF_HOTKEYS, config.get("atalho_gif"))
        self.gif_hotkey.changed.connect(self.change_gif_hotkey)
        self.gif_hotkey.other.connect(lambda: self.pick_key(self.change_gif_hotkey))
        row(card, "Atalho do GIF", "Abre já no modo de gravação", self.gif_hotkey, badges.badge(config, "gif"))
        self._switch_row(card, "gif_cliques", "Mostrar os cliques", "Um anel amarelo onde você clicar",
                         "cliques")
        self._switch_row(card, "gif_teclas", "Mostrar os atalhos",
                         "Só como Ctrl+C. O que você digita não aparece", "cliques")

    def _links(self, column):
        self.links = QVBoxLayout()
        self.links.setSpacing(12)
        column.addLayout(self.links)

    def _show_links(self):
        while self.links.count():
            old = self.links.takeAt(0).widget()
            old.hide()
            old.deleteLater()
        self.link_hints = {}
        card = self._card(self.links)
        found = share.load(self.app.config)
        if not found:
            text = QLabel(tr("Nenhum link no ar. Na captura, aperte Ctrl+L para publicar."))
            text.setObjectName("muted")
            card.body.addWidget(text)
        for link in found:
            created, expires = (datetime.fromtimestamp(moment) for moment in (link.created, link.expires))
            hint = row(card, created.strftime(tr("%d/%m às %H:%M")), "",
                       side_by_side(button("Copiar link", lambda item=link: self.copy_link(item)),
                                    button("Abrir", lambda item=link: QDesktopServices.openUrl(QUrl(item.url)), "ghost"),
                                    button("Apagar", lambda item=link: self.ask_remove_link(item), "ghost")))
            hint.setText(tr("Sai do ar em {date}").format(date=expires.strftime(tr("%d/%m/%Y"))))
            self.link_hints[link.id] = hint

    def _check_links(self):
        for link in share.load(self.app.config)[:CHECKED_LINKS]:
            self.app.session.sharer.check(link, lambda state, item=link: self._link_checked(item, state))

    def _link_checked(self, link, state):
        if state == share.GONE:
            share.forget(self.app.config, link)
        hint = self.link_hints.get(link.id)
        if not hint or not isValid(hint):
            return
        if state == share.REVIEW:
            hint.setText(tr("Fora do ar enquanto analisamos uma denúncia"))
        elif state == share.GONE:
            hint.setText(tr("Já saiu do ar"))

    def copy_link(self, link):
        QGuiApplication.clipboard().setText(link.url)
        self.panel.notify(tr("Link copiado."))

    def ask_remove_link(self, link):
        Modal(self.panel, tr("Tirar a imagem do ar?"),
              tr("O link para de funcionar e não dá para voltar atrás. Quem já salvou a imagem continua com ela."),
              tr("Apagar"), lambda: self.app.session.sharer.remove(link, lambda ok: self._link_removed(link, ok)),
              danger=True).open()

    def _link_removed(self, link, removed):
        if not removed:
            self.panel.notify(tr("Não consegui apagar agora. A imagem continua no ar."), warning=True)
            return
        share.forget(self.app.config, link)
        self._show_links()
        self.panel.notify(tr("Imagem fora do ar."))

    def _mark(self, column):
        config = self.app.config
        card = self._card(column)
        self._switch_row(card, "marca", "Assinar os prints", "Coloca seu nome ou logo em um canto", "marca")
        self.mark_text = QLineEdit(config.get("marca_texto"))
        self.mark_text.setMaxLength(60)
        self.mark_text.setFixedWidth(200)
        self.mark_text.setPlaceholderText(tr("Seu nome ou @"))
        self.mark_text.textChanged.connect(lambda text: self.save("marca_texto", text))
        row(card, "Texto", "Aparece junto do logo", self.mark_text)
        self.remove_logo = button("Tirar", lambda: (self.save("marca_logo", ""), self.refresh()), "ghost")
        self.logo_hint = row(card, "Logo", "",
                             side_by_side(self.remove_logo, button("Escolher imagem", self.choose_logo)))
        self.corner = Dropdown(CORNER_LABELS, config.get("marca_canto"),
                               label=lambda corner: tr(CORNER_LABELS[corner]))
        self.corner.changed.connect(lambda value: self.save("marca_canto", value))
        row(card, "Canto", "Onde a marca fica", self.corner)

    def _alerts(self, column):
        config = self.app.config
        card = self._card(column)
        self._switch_row(card, "notificacoes", "Notificações do Windows",
                         "Avisa ao copiar e salvar. Erros aparecem sempre")
        self.sound = Dropdown(notifications.SOUNDS, config.get("som"),
                              label=lambda name: tr(notifications.SOUNDS[name]))
        self.sound.changed.connect(self.change_sound)
        self.other_sound = button("Trocar", self.choose_sound, "ghost")
        self.sound_hint = row(card, "Som da notificação", "",
                              side_by_side(self.other_sound, button("Ouvir", self.listen), self.sound),
                              badges.badge(config, "sons"))

    def _general(self, column):
        card = self._card(column)
        self.language = Segmented(LANGUAGES, i18n.current, label=LANGUAGES.get)
        self.language.changed.connect(self.change_language)
        row(card, "Idioma", "Português ou inglês", self.language)
        self.startup = Switch(startup.is_enabled())
        self.startup.toggled.connect(self.change_startup)
        row(card, "Abrir junto com o Windows", "Para o atalho funcionar desde o começo", self.startup)
        card = self._card(column, "Atualizações")
        for key, text, description in SWITCHES:
            self._switch_row(card, key, text, description)

    def _shortcuts(self, column):
        self._card(column).body.addLayout(shortcut_grid())

    def _about(self, column):
        card = self._card(column)
        version = QLabel(f"{APP_NAME} {VERSION}")
        version.setObjectName("title")
        card.body.addWidget(version)
        row(card, "Atualização", "Procura uma versão nova agora",
            button("Verificar atualização", self.check_update))
        row(card, "Boas-vindas", "As três telas da primeira abertura", button("Ver de novo", self.app.show_welcome))
        row(card, "Registro de erros", "Ajuda a descobrir o que deu errado",
            button("Abrir pasta", self.open_log))

        card = self._card(column, "Seus ajustes")
        row(card, "Cópia dos ajustes", "Para levar a outro computador. Pastas e imagens não vão junto",
            side_by_side(button("Trazer", self.import_settings), button("Guardar", self.export_settings)),
            badges.badge(self.app.config, "backup"))
        row(card, "Restaurar o padrão", "Seus prints e a pasta escolhida continuam como estão",
            button("Restaurar", self.ask_reset, "ghost"))


    def show_section(self, key):
        self.current = key
        self.stack.setCurrentIndex([name for name, _, _ in SECTIONS].index(key))
        for name, tab in self.tabs.items():
            tab.set_style("selected" if name == key else "ghost")
        if key == "links" and share.enabled():
            self._show_links()
            self._check_links()

    def refresh(self):
        config = self.app.config
        self.hotkey.set_value(config.get("atalho"))
        self.gif_hotkey.set_value(config.get("atalho_gif"))
        self.switches["marca"].setChecked(config.get("marca"))
        self.startup.blockSignals(True)
        self.startup.setChecked(startup.is_enabled())
        self.startup.position.value = float(self.startup.isChecked())
        self.startup.blockSignals(False)
        logo = config.get("marca_logo")
        self.remove_logo.setVisible(bool(logo))
        self.logo_hint.setText(Path(logo).name if logo else tr("Nenhuma imagem escolhida"))
        folder = config.get("pasta")
        self.folder_hint.setText(self.folder_hint.fontMetrics().elidedText(folder, Qt.ElideMiddle, 260))
        self.folder_hint.setToolTip(folder)
        count, size = storage.usage(folder)
        megabytes = f"{size / 1024 / 1024:.1f}"
        if i18n.current != "en":
            megabytes = megabytes.replace(".", ",")
        self.usage.setText(tr("{count} na pasta, {size} MB").format(count=count, size=megabytes))
        self._show_sound()
        self._show_links()

    def _show_sound(self):
        own = self.app.config.get("som") == "arquivo"
        self.other_sound.setVisible(own)
        path = self.app.config.get("som_arquivo")
        self.sound_hint.setText(Path(path).name if own and path else tr("Toca quando o aviso aparece"))

    def save(self, key, value):
        self.app.config.set(key, value)


    def repeat_area(self):
        self.panel.hide()
        QTimer.singleShot(250, self.app.session.repeat_area)

    def change_cleanup(self, choice):
        config = self.app.config
        old = config.get("limpeza")
        now = [] if choice == "nunca" else cleanup.expired(config.get("pasta"), int(choice),
                                                           keep=favorites.load(config))
        if not now:
            self.save("limpeza", choice)
            return
        self.cleanup.set_value(old)

        def confirm():
            self.save("limpeza", choice)
            self.cleanup.set_value(choice)
            self.app.clean_old_prints()
            self.refresh()

        Modal(self.panel, tr("Apagar prints antigos?"),
              tr("Vão para a Lixeira agora: {count}. Daqui em diante, o mesmo acontece com os que passarem do prazo.")
              .format(count=len(now)), tr("Apagar"), confirm, danger=True).open()

    def choose_logo(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("Escolher imagem"), "", "PNG, JPG (*.png *.jpg *.jpeg)")
        if not path:
            return
        if QPixmap(path).isNull():
            self.panel.notify(tr("Não consegui abrir essa imagem."), warning=True)
            return
        self.save("marca_logo", path)
        self.refresh()

    def _pick_sound(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("Escolher som"), "", "WAV (*.wav)")
        if path:
            self.save("som_arquivo", path)
        return bool(path)

    def change_sound(self, name):
        if name == "arquivo" and not self._pick_sound():
            self.sound.set_value(self.app.config.get("som"))
            return
        self.save("som", name)
        self._show_sound()
        self.listen()

    def choose_sound(self):
        if self._pick_sound():
            self._show_sound()
            self.listen()

    def listen(self):
        config = self.app.config
        redirect, self.app.tray.redirect = self.app.tray.redirect, None
        try:
            self.app.tray.notify(tr("Esse é o som escolhido."), sound=config.get("som"),
                                 sound_file=config.get("som_arquivo"))
        finally:
            self.app.tray.redirect = redirect

    def pick_key(self, change):
        KeyCapture(self.panel, self.app, change).open()

    def change_hotkey(self, name):
        old = self.app.config.get("atalho")
        if name == self.app.config.get("atalho_gif"):
            self.hotkey.set_value(old)
            self.panel.notify(tr("{name} já é o atalho do GIF.").format(name=name), warning=True)
            return
        if self.app.register_hotkey(name):
            self.save("atalho", name)
            self.hotkey.set_value(name)
            self.panel.notify(tr("Agora o atalho é {name}.").format(name=name))
        else:
            self.app.register_hotkey(old)
            self.hotkey.set_value(old)
            self.panel.notify(tr("Outro programa já usa {name}. Continuei com {old}.").format(name=name, old=tr(old)), warning=True)

    def change_gif_hotkey(self, name):
        old = self.app.config.get("atalho_gif")
        if name == self.app.config.get("atalho"):
            self.gif_hotkey.set_value(old)
            self.panel.notify(tr("{name} já é o atalho da captura.").format(name=name), warning=True)
            return
        if self.app.register_gif_hotkey(name):
            self.save("atalho_gif", name)
            self.gif_hotkey.set_value(name)
            self.panel.notify(tr("Atalho do GIF desligado.") if name == hotkeys.OFF
                              else tr("Agora o atalho do GIF é {name}.").format(name=name))
        else:
            self.app.register_gif_hotkey(old)
            self.gif_hotkey.set_value(old)
            self.panel.notify(tr("Outro programa já usa {name}. Continuei com {old}.").format(name=name, old=tr(old)), warning=True)

    def change_language(self, code):
        QTimer.singleShot(0, lambda: self.app.change_language(code))

    def change_startup(self, on):
        try:
            startup.set_enabled(on)
        except OSError as error:
            self.panel.notify(tr("Não deu para mudar isso: {error}").format(error=error), warning=True)
            self.refresh()

    def choose_folder(self):
        chosen = QFileDialog.getExistingDirectory(self, tr("Onde salvar os prints"),
                                                  self.app.config.get("pasta"), QFileDialog.ShowDirsOnly)
        if chosen:
            self.save("pasta", chosen)
            self.refresh()
            self.panel.notify(tr("Pasta trocada."))

    def check_update(self):
        if self.app.updates.release:
            self.app.updates.offer()
        else:
            self.app.updates.check_now()

    def open_log(self):
        folder = storage.ensure_folder(errors.log_path().parent)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def export_settings(self):
        path, _ = QFileDialog.getSaveFileName(self, tr("Guardar ajustes"), "flagrashot-ajustes.json",
                                              "JSON (*.json)")
        if not path:
            return
        try:
            backup.export(self.app.config, path)
        except OSError as error:
            self.panel.notify(tr("Não deu para guardar: {error}").format(error=error), warning=True)
            return
        self.panel.notify(tr("Ajustes guardados."))

    def import_settings(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("Trazer ajustes"), "", "JSON (*.json)")
        if not path:
            return
        try:
            values = backup.load(path)
        except (OSError, ValueError, RecursionError):
            self.panel.notify(tr("Esse arquivo não tem ajustes do {app}.").format(app=APP_NAME), warning=True)
            return
        self._replace(lambda: backup.apply(self.app.config, values), tr("Ajustes trazidos."))

    def ask_reset(self):
        Modal(self.panel, tr("Restaurar o padrão?"),
              tr("Atalhos, sons e chaves voltam como vieram. A limpeza automática fica desligada."),
              tr("Restaurar"), lambda: self._replace(lambda: backup.reset(self.app.config),
                                                     tr("Ajustes restaurados.")), danger=True).open()

    def _replace(self, change, done):
        app = self.app
        QTimer.singleShot(0, lambda: app.replace_settings(change, done))
