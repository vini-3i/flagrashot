from functools import lru_cache

from PySide6.QtCore import QMimeData, QPointF, QRect, QRectF, QSize, Qt, QUrl
from PySide6.QtGui import QColor, QFont, QImageReader, QPainter, QPainterPath, QPixmap

from flagra.ui import theme

SHARPNESS = 2


def file_data(path):
    data = QMimeData()
    data.setUrls([QUrl.fromLocalFile(str(path))])
    return data


def paint_tag(painter, box, text):
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    font = QFont(painter.font())
    font.setPixelSize(11)
    font.setWeight(QFont.Bold)
    painter.setFont(font)
    tag = QRectF(0, 0, painter.fontMetrics().horizontalAdvance(text) + 14, 20)
    tag.moveBottomLeft(box.bottomLeft() + QPointF(8, -8))
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(theme.BLACK))
    painter.drawRoundedRect(tag, 6, 6)
    painter.setPen(QColor(theme.YELLOW))
    painter.drawText(tag, Qt.AlignCenter, text)
    painter.restore()


@lru_cache(maxsize=240)
def _load(path, _changed, width, height):
    reader = QImageReader(path)
    size = reader.size()
    room = QSize(width, height)
    if size.isValid() and (size.width() > width or size.height() > height):
        scaled = size.scaled(room, Qt.KeepAspectRatioByExpanding)
        reader.setScaledSize(scaled)
        reader.setScaledClipRect(QRect((scaled.width() - width) // 2, 0, width, height))
    return QPixmap.fromImage(reader.read())


def cover(path, size):
    try:
        changed = path.stat().st_mtime_ns
    except OSError:
        return QPixmap()
    return _load(str(path), changed, size.width() * SHARPNESS, size.height() * SHARPNESS)


def paint_cover(painter, box, picture, radius):
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    shape = QPainterPath()
    shape.addRoundedRect(box, radius, radius)
    painter.setClipPath(shape)
    painter.fillRect(box, QColor(theme.RAISED))
    if not picture.isNull():
        width, height = picture.width() / SHARPNESS, picture.height() / SHARPNESS
        if width >= box.width() / 2 and height >= box.height() / 2:
            scale = max(box.width() / width, box.height() / height)
            width, height = width * scale, height * scale
        top = box.top() if height >= box.height() else box.center().y() - height / 2
        painter.drawPixmap(QRectF(box.center().x() - width / 2, top, width, height),
                           picture, QRectF(picture.rect()))
    painter.restore()
