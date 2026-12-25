from PySide6.QtCore import QPoint, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPixmap

FRAMES = (("Amarela", "#FFD400"), ("Escura", "#111111"), ("Branca", "#FFFFFF"))
MARGIN, RADIUS, GAP = 0.07, 14, 16
MAX_SIDE = 16000


def framed(image, color):
    margin = max(32, round(max(image.width(), image.height()) * MARGIN))
    out = QPixmap(image.width() + margin * 2, image.height() + margin * 2)
    out.fill(QColor(color))
    box = QRectF(margin, margin, image.width(), image.height())
    painter = QPainter(out)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(0, 0, 0, 60))
    painter.drawRoundedRect(box.translated(0, margin * 0.2), RADIUS, RADIUS)
    clip = QPainterPath()
    clip.addRoundedRect(box, RADIUS, RADIUS)
    painter.setClipPath(clip)
    painter.drawPixmap(box, image, QRectF(image.rect()))
    painter.end()
    return out


def join(images, side_by_side=False, background="#111111"):
    images = [image.toImage() for image in images]
    for image in images:
        image.setDevicePixelRatio(1)
    widths, heights = [i.width() for i in images], [i.height() for i in images]
    gaps = GAP * (len(images) + 1)
    width = sum(widths) + gaps if side_by_side else max(widths) + GAP * 2
    height = max(heights) + GAP * 2 if side_by_side else sum(heights) + gaps
    if max(width, height) > MAX_SIDE:
        return None
    out = QPixmap(width, height)
    out.fill(QColor(background))
    painter = QPainter(out)
    spot = GAP
    for image in images:
        place = (QPoint(spot, (height - image.height()) // 2) if side_by_side
                 else QPoint((width - image.width()) // 2, spot))
        painter.drawImage(place, image)
        spot += (image.width() if side_by_side else image.height()) + GAP
    painter.end()
    return out


MARK_CORNERS = ("inferior-direito", "inferior-esquerdo", "superior-direito", "superior-esquerdo")


def watermark(painter, area, text, logo=None, corner=MARK_CORNERS[0]):
    text = text.strip()
    if not text and (logo is None or logo.isNull()):
        return
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    height = max(14.0, min(area.width() * 0.04, area.height() * 0.12))
    margin = height * 0.5
    font = QFont(painter.font())
    font.setPixelSize(round(height * 0.7))
    font.setBold(True)
    text_width = QFontMetricsF(font).horizontalAdvance(text) if text else 0
    logo_width = 0
    if logo is not None and not logo.isNull():
        logo_width = min(height * logo.width() / logo.height(), area.width() * 0.3)
    gap = height * 0.3 if text and logo_width else 0
    width = logo_width + gap + text_width + height * 0.7
    fit = min(1.0, (area.width() - 2 * margin) / width)
    x = area.right() - margin - width * fit if corner.endswith("direito") else area.left() + margin
    y = area.bottom() - margin - height * 1.3 * fit if corner.startswith("inferior") else area.top() + margin
    painter.translate(x, y)
    painter.scale(fit, fit)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(0, 0, 0, 140))
    painter.drawRoundedRect(QRectF(0, 0, width, height * 1.3), height * 0.3, height * 0.3)
    left = height * 0.35
    if logo_width:
        painter.drawPixmap(QRectF(left, height * 0.15, logo_width, height), logo, QRectF(logo.rect()))
        left += logo_width + gap
    if text:
        painter.setFont(font)
        painter.setPen(QColor("#FFFFFF"))
        painter.drawText(QRectF(left, 0, text_width + 2, height * 1.3), Qt.AlignVCenter, text)
    painter.restore()
