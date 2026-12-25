from PySide6.QtCore import QMarginsF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QImage, QPageLayout, QPageSize, QPainter, QPdfWriter

from flagra.ui import theme

WIDTH, MARGIN = 1200, 48
MAX_HEIGHT = 16000
CIRCLE = 56


def _font(size, weight=QFont.Normal):
    font = QFont("Segoe UI")
    font.setPixelSize(size)
    font.setWeight(weight)
    return font


def _height(text, font, width):
    box = QFontMetricsF(font).boundingRect(QRectF(0, 0, width, 4000), Qt.TextWordWrap, text)
    return int(box.height()) + 1


def block(picture, number, caption, title=""):
    inner = WIDTH - 2 * MARGIN
    if picture.width() > inner:
        picture = picture.scaledToWidth(inner, Qt.SmoothTransformation)
    heading, body = _font(40, QFont.Bold), _font(28)
    title_height = _height(title, heading, inner) + 24 if title else 0
    text_width = inner - CIRCLE - 20
    text_height = max(CIRCLE, _height(caption, body, text_width)) if caption else CIRCLE
    image = QImage(WIDTH, MARGIN + title_height + text_height + 20 + picture.height() + MARGIN // 2,
                   QImage.Format_RGB32)
    image.fill(QColor("#FFFFFF"))
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    y = MARGIN
    if title:
        painter.setFont(heading)
        painter.setPen(QColor(theme.BLACK))
        painter.drawText(QRectF(MARGIN, y, inner, title_height), Qt.TextWordWrap, title)
        y += title_height
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(theme.YELLOW))
    painter.drawEllipse(MARGIN, y, CIRCLE, CIRCLE)
    painter.setPen(QColor(theme.BLACK))
    painter.setFont(_font(28, QFont.Bold))
    painter.drawText(QRectF(MARGIN, y, CIRCLE, CIRCLE), Qt.AlignCenter, str(number))
    painter.setFont(body)
    painter.drawText(QRectF(MARGIN + CIRCLE + 20, y, text_width, text_height),
                     Qt.TextWordWrap | Qt.AlignVCenter, caption)
    y += text_height + 20
    x = (WIDTH - picture.width()) // 2
    painter.drawImage(x, y, picture)
    painter.setBrush(Qt.NoBrush)
    painter.setPen(QColor("#D9D9D9"))
    painter.drawRect(x, y, picture.width() - 1, picture.height() - 1)
    painter.end()
    return image


def blocks(images, captions, title):
    return [block(image, number, caption.strip(), title.strip() if number == 1 else "")
            for number, (image, caption) in enumerate(zip(images, captions), 1)]


def as_image(images, captions, title=""):
    parts = blocks(images, captions, title)
    height = sum(part.height() for part in parts) + MARGIN // 2
    if not parts or height > MAX_HEIGHT:
        return None
    result = QImage(WIDTH, height, QImage.Format_RGB32)
    result.fill(QColor("#FFFFFF"))
    painter = QPainter(result)
    y = 0
    for part in parts:
        painter.drawImage(0, y, part)
        y += part.height()
    painter.end()
    return result


def write_pdf(path, images, captions, title=""):
    writer = QPdfWriter(str(path))
    writer.setPageSize(QPageSize(QPageSize.A4))
    writer.setPageMargins(QMarginsF(10, 10, 10, 10), QPageLayout.Millimeter)
    writer.setResolution(150)
    writer.setTitle(title.strip() or "FlagraShot")
    painter = QPainter()
    if not painter.begin(writer):
        return False
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    for index, part in enumerate(blocks(images, captions, title)):
        if index:
            writer.newPage()
        page = painter.viewport()
        scale = min(page.width() / part.width(), page.height() / part.height())
        painter.drawImage(QRectF((page.width() - part.width() * scale) / 2, 0,
                                 part.width() * scale, part.height() * scale), part)
    return painter.end()
