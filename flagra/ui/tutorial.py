from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QLineEdit, QScrollArea, QVBoxLayout, QWidget

from flagra import APP_NAME
from flagra.core.i18n import tr
from flagra.ui.components.controls import Button


class TutorialDialog(QDialog):
    def __init__(self, parent, paths, save):
        super().__init__(parent)
        self.save = save
        self.setWindowTitle(APP_NAME)
        self.setModal(True)
        self.resize(560, 480)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(10)
        heading = QLabel(tr("Passo a passo"))
        heading.setStyleSheet("font-size: 20px; font-weight: 800;")
        layout.addWidget(heading)
        self.title = QLineEdit()
        self.title.setPlaceholderText(tr("Título (opcional)"))
        self.title.setMaxLength(80)
        layout.addWidget(self.title)
        content = QWidget()
        steps = QVBoxLayout(content)
        steps.setContentsMargins(0, 0, 6, 0)
        steps.setAlignment(Qt.AlignTop)
        self.captions = []
        for number, path in enumerate(paths, 1):
            row = QHBoxLayout()
            picture = QLabel()
            picture.setFixedSize(96, 64)
            picture.setAlignment(Qt.AlignCenter)
            picture.setPixmap(QPixmap(str(path)).scaled(96, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            caption = QLineEdit()
            caption.setPlaceholderText(tr("O que fazer no passo {number}").format(number=number))
            caption.setMaxLength(160)
            row.addWidget(picture)
            row.addWidget(caption, 1)
            steps.addLayout(row)
            self.captions.append(caption)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)
        row = QHBoxLayout()
        cancel = Button(tr("Cancelar"), "ghost")
        cancel.clicked.connect(self.reject)
        pdf = Button(tr("Salvar PDF"))
        pdf.clicked.connect(lambda: self.finish("pdf"))
        image = Button(tr("Salvar imagem"), "primary")
        image.clicked.connect(lambda: self.finish("png"))
        row.addWidget(cancel)
        row.addStretch()
        row.addWidget(pdf)
        row.addWidget(image)
        layout.addLayout(row)

    def finish(self, kind):
        if self.save(kind, self.title.text(), [caption.text() for caption in self.captions]):
            self.accept()
