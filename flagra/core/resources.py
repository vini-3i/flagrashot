from pathlib import Path

from PySide6.QtGui import QIcon, QPixmap

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def icon():
    return QIcon(str(ASSETS / "icon.png"))


def pixmap(name):
    return QPixmap(str(ASSETS / f"{name}.png"))
