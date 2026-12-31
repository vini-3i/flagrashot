from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QLabel

from flagra.core.i18n import tr
from flagra.services import share

SHORTCUTS = (("Ctrl+C ou Enter", "copiar"), ("Ctrl+S", "salvar"), ("Ctrl+A", "tela toda"),
             ("Ctrl+Z / Ctrl+Y", "desfazer e refazer"), ("Ctrl+T", "copiar o texto"),
             ("Ctrl+Shift+T", "conferir o texto lido"),
             ("Ctrl+P", "fixar na tela"), ("Ctrl+L", "publicar e copiar o link"), ("C", "copiar a cor do ponto"),
             ("Shift ao arrastar", "linha reta ou lados iguais"), ("Dois cliques no texto", "corrigir o que escreveu"),
             ("P, L, S, R", "pintar, linha, seta, retângulo"),
             ("T, F, N, E", "texto, balão, número, carimbo"), ("M, K, B", "marca-texto, tarja, borrar"),
             ("V", "mover e apagar"), ("Esc", "sair"))


def shortcut_grid():
    grid = QGridLayout()
    grid.setContentsMargins(8, 6, 8, 6)
    grid.setHorizontalSpacing(18)
    grid.setColumnStretch(1, 1)
    grid.setVerticalSpacing(7)
    shown = [item for item in SHORTCUTS if item[0] != "Ctrl+L" or share.enabled()]
    for line, (keys, action) in enumerate(shown):
        cap = QLabel(tr(keys))
        cap.setObjectName("cap")
        grid.addWidget(cap, line, 0, alignment=Qt.AlignLeft)
        grid.addWidget(QLabel(tr(action)), line, 1)
    return grid
