from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QLabel

from flagra.core.i18n import tr

SHORTCUTS = (("Ctrl+C ou Enter", "copiar"), ("Ctrl+S", "salvar"), ("Ctrl+A", "tela toda"),
             ("Ctrl+Z / Ctrl+Y", "desfazer e refazer"), ("Ctrl+T", "copiar o texto"),
             ("Ctrl+P", "fixar na tela"), ("C", "copiar a cor do ponto"), ("P, L, S, R", "pintar, linha, seta, retângulo"),
             ("T, F, N, E", "texto, balão, número, carimbo"), ("M, K, B", "marca-texto, tarja, borrar"),
             ("V", "mover e apagar"), ("Esc", "sair"))


def shortcut_grid():
    grid = QGridLayout()
    grid.setContentsMargins(8, 6, 8, 6)
    grid.setHorizontalSpacing(18)
    grid.setColumnStretch(1, 1)
    grid.setVerticalSpacing(7)
    for line, (keys, action) in enumerate(SHORTCUTS):
        cap = QLabel(tr(keys))
        cap.setObjectName("cap")
        grid.addWidget(cap, line, 0, alignment=Qt.AlignLeft)
        grid.addWidget(QLabel(tr(action)), line, 1)
    return grid
