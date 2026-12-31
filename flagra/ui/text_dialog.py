from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QFont, QFontDatabase, QGuiApplication, QKeySequence, QShortcut
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPlainTextEdit, QVBoxLayout

from flagra import APP_NAME
from flagra.core.i18n import tr
from flagra.services import layout as reading
from flagra.ui import theme
from flagra.ui.components.controls import Button

PICTURE = (640, 230)


class TextDialog(QDialog):
    """A imagem em cima e o texto lido embaixo, para corrigir antes de colar."""

    def __init__(self, image, text):
        super().__init__()
        self.original = text
        self.joined = False
        self.setWindowTitle(APP_NAME)
        self.setWindowFlag(Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_DeleteOnClose)
        column = QVBoxLayout(self)
        column.setContentsMargins(26, 22, 26, 22)
        column.setSpacing(14)
        heading = QLabel(tr("Texto da imagem"))
        heading.setStyleSheet("font-size: 24px; font-weight: 800;")
        column.addWidget(heading)
        self.picture = QLabel()
        self.picture.setAlignment(Qt.AlignCenter)
        self.picture.setStyleSheet(f"background: {theme.SIDE}; border-radius: 14px; padding: 10px;")
        self.picture.setPixmap(self._fit(image))
        column.addWidget(self.picture)
        self.editor = QPlainTextEdit(text)
        self.editor.setAccessibleName(tr("Texto da imagem"))
        self.editor.setMinimumSize(PICTURE[0], 200)
        self.editor.setTabStopDistance(120)
        # recuo só alinha com letra de largura fixa
        font = QFontDatabase.systemFont(QFontDatabase.FixedFont) if reading.is_code(text) else QFont(self.font())
        font.setPixelSize(14)
        self.editor.setFont(font)
        self.editor.selectionChanged.connect(self._name_copy)
        column.addWidget(self.editor, 1)
        row = QHBoxLayout()
        close = Button(tr("Fechar"), "ghost")
        close.clicked.connect(self.close)
        self.join_button = Button(tr("Juntar linhas"))
        self.join_button.setToolTip(tr("Tira as quebras no meio das frases"))
        self.join_button.setVisible(reading.unwrap(text) != text)
        self.join_button.clicked.connect(self.toggle_lines)
        self.copy_button = Button(tr("Copiar tudo"), "primary")
        self.copy_button.clicked.connect(self.copy)
        row.addWidget(close)
        row.addStretch()
        row.addWidget(self.join_button)
        row.addWidget(self.copy_button)
        column.addLayout(row)
        self.reset = QTimer(self, singleShot=True, interval=1500, timeout=self._name_copy)
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self.copy)

    def _fit(self, image):
        ratio = self.devicePixelRatioF()
        width, height = (round(side * ratio) for side in PICTURE)
        if image.width() > width or image.height() > height:
            image = image.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        image.setDevicePixelRatio(ratio)
        return image

    def _name_copy(self):
        chosen = self.editor.textCursor().hasSelection()
        self.copy_button.setText(tr("Copiar seleção") if chosen else tr("Copiar tudo"))

    def toggle_lines(self):
        if self.joined:
            text = self.original
        else:
            self.original = self.editor.toPlainText()
            text = reading.unwrap(self.original)
        self.joined = not self.joined
        self.editor.setPlainText(text)
        self.join_button.setText(tr("Voltar as linhas") if self.joined else tr("Juntar linhas"))

    def copy(self):
        cursor = self.editor.textCursor()
        text = cursor.selection().toPlainText() if cursor.hasSelection() else self.editor.toPlainText()
        if text:
            QGuiApplication.clipboard().setText(text)
            self.copy_button.setText(tr("Copiado"))
            self.reset.start()
