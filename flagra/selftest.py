import hashlib
import io
import sys
import tempfile
import traceback
from pathlib import Path

from PySide6.QtCore import QPointF, QRect, QSettings
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPixmap
from PySide6.QtNetwork import QSslSocket
from PySide6.QtSvg import QSvgRenderer

from flagra.core import errors, i18n, resources
from flagra.core.config import Config
from flagra.services.gif import GifBuilder
from flagra.ui.overlay import Overlay
from flagra.ui.panel import Panel
from flagra.ui.recorder import Recorder
from flagra.ui.shapes import SHAPES, TOOLS, Shape


def check():
    for name in ("icon", "mascot", "install", "install_en", "logo", "banner", "avatar"):
        assert not resources.pixmap(name).isNull(), name
    for name in (*(tool for tool, _ in TOOLS + SHAPES[1:]), "mover", "lista"):
        assert not QImage(str(resources.ASSETS / "tools" / f"{name}.png")).isNull(), name

    i18n.set_language("pt-BR")
    assert i18n.install_qt_translation(), "falta a tradução do Qt"

    assert "schannel" in QSslSocket.availableBackends() and QSslSocket.supportsSsl(), "sem HTTPS"
    assert hashlib.sha256(b"flagra").hexdigest(), "sem SHA-256"
    with tempfile.TemporaryDirectory() as folder:
        sample = QImage(8, 8, QImage.Format_RGB32)
        sample.fill(QColor("#336699"))
        for extension in ("png", "jpg"):
            path = str(Path(folder) / f"amostra.{extension}")
            assert sample.save(path) and not QImage(path).isNull(), extension
    assert QSvgRenderer(str(resources.ASSETS / "discord.svg")).isValid(), "sem SVG"

    builder = GifBuilder()
    builder.add(2, 1, b"\xff\x00\x00\x00\xff\x00", 100)
    builder.add(2, 1, b"\x00\x00\xff\x00\xff\x00", 100)
    target = io.BytesIO()
    builder.save(target)
    assert target.getvalue().startswith(b"GIF89a")

    shot = QPixmap(200, 120)
    shot.fill(QColor("#336699"))
    overlay = Overlay(None, QGuiApplication.primaryScreen(), shot)
    overlay.selection = QRect(0, 0, 200, 120)
    for name, _ in TOOLS + SHAPES[1:]:
        overlay.shapes.append(Shape(name, QColor("red"), [QPointF(10, 10), QPointF(90, 60)], "1",
                                    source=shot))
    assert not overlay.cropped().isNull()
    assert Recorder and Panel


def run():
    with tempfile.TemporaryDirectory() as folder:
        try:
            Config(QSettings(str(Path(folder) / "teste.ini"), QSettings.IniFormat)).get("atalho")
            check()
        except Exception:
            errors.write(*sys.exc_info())
            if sys.stderr:
                traceback.print_exc()
            return 1
    return 0
