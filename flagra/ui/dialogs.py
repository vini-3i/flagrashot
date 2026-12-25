from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox

from flagra import APP_NAME
from flagra.ui.components import motion


def _box(icon, text, buttons=QMessageBox.Ok):
    box = QMessageBox(icon, APP_NAME, text, buttons)
    box.setWindowFlag(Qt.WindowStaysOnTopHint)
    box.setWindowOpacity(0)
    motion.animate(box, 0.0, 1.0, box.setWindowOpacity)
    return box


def ask(text):
    box = _box(QMessageBox.Question, text, QMessageBox.Yes | QMessageBox.No)
    box.setDefaultButton(QMessageBox.No)
    return box.exec() == QMessageBox.Yes


def tell(text):
    _box(QMessageBox.Information, text).exec()
