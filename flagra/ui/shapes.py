import math
from dataclasses import dataclass, field, replace

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPainterPathStroker,
                           QPen, QPixmap, QPolygonF)

from flagra.ui import theme

TOOLS = (("caneta", "Pintar"), ("linha", "Linha"), ("seta", "Seta"), ("retangulo", "Retângulo"),
         ("marcador", "Marca-texto"), ("texto", "Texto"), ("balao", "Balão de fala"),
         ("numero", "Número de passo"), ("carimbo", "Carimbo"),
         ("tarja", "Tarja"), ("borrar", "Borrar"),
         ("regua", "Régua"), ("holofote", "Holofote"))
SHAPES = (("retangulo", "Retângulo"), ("elipse", "Círculo"), ("triangulo", "Triângulo"),
          ("losango", "Losango"), ("estrela", "Estrela"))
SHAPE_NAMES = dict(SHAPES)
TOOL_DETAILS = {"caneta": "Desenhe à mão livre", "linha": "Arraste para traçar",
                "seta": "Aponte o que importa", "retangulo": "Contorne uma área",
                "marcador": "Destaque um trecho", "texto": "Clique e escreva",
                "numero": "Clique para marcar 1, 2, 3", "tarja": "Esconde dados por completo",
                "balao": "Arraste do ponto até onde o balão fica", "carimbo": "Clique para carimbar",
                "borrar": "Para senha, prefira a tarja",
                "elipse": "Circule o que importa", "triangulo": "Chame atenção",
                "losango": "Marque um ponto de decisão", "estrela": "Destaque um favorito",
                "regua": "Arraste para medir em pixels", "holofote": "Escurece tudo menos a área"}
STAMPS = (("certo", "Certo", "#128A3E"), ("errado", "Errado", theme.RED), ("atencao", "Atenção", theme.YELLOW),
          ("duvida", "Dúvida", "#2457FF"), ("ideia", "Ideia", theme.YELLOW), ("amei", "Amei", "#FFFFFF"))
STAMP_NAMES = {ident: name for ident, name, _ in STAMPS}
CURSOR = ((0, 0), (0, 17), (4, 13), (7, 20), (10, 19), (7, 12), (12, 12))
BALLOON_WIDTH = 240
COLORS = (("Vermelho", theme.RED), ("Amarelo", theme.YELLOW), ("Verde-água", "#00A6A6"),
          ("Azul", "#2457FF"), ("Preto", theme.BLACK), ("Branco", "#FFFFFF"))
MIN_WIDTH, MAX_WIDTH, DEFAULT_WIDTH = 2, 12, 4
GRAB = 14


def straight(tool, start, point):
    """Com Shift: linha de 45 em 45 graus e forma com lados iguais."""
    dx, dy = point.x() - start.x(), point.y() - start.y()
    if tool in ("linha", "seta", "regua"):
        turn = math.radians(round(math.degrees(math.atan2(dy, dx)) / 45) * 45)
        length = dx * math.cos(turn) + dy * math.sin(turn)
        return start + QPointF(length * math.cos(turn), length * math.sin(turn))
    if tool in SHAPE_NAMES or tool in ("tarja", "borrar", "holofote"):
        side = max(abs(dx), abs(dy))
        return start + QPointF(math.copysign(side, dx), math.copysign(side, dy))
    return point


def outline(tool, box):
    path = QPainterPath()
    if tool == "retangulo":
        path.addRect(box)
        return path
    if tool == "elipse":
        path.addEllipse(box)
        return path
    center, rx, ry = box.center(), box.width() / 2, box.height() / 2
    if tool == "triangulo":
        points = [QPointF(center.x(), box.top()), box.bottomRight(), box.bottomLeft()]
    elif tool == "losango":
        points = [QPointF(center.x(), box.top()), QPointF(box.right(), center.y()),
                  QPointF(center.x(), box.bottom()), QPointF(box.left(), center.y())]
    else:
        points = []
        for index in range(10):
            angle = math.pi * (index / 5 - 0.5)
            size = 1 if index % 2 == 0 else 0.42
            points.append(center + QPointF(rx * size * math.cos(angle), ry * size * math.sin(angle)))
    path.addPolygon(QPolygonF(points))
    path.closeSubpath()
    return path


def paint_stamp(painter, kind, center, radius):
    color = QColor(next((value for ident, _, value in STAMPS if ident == kind), STAMPS[0][2]))
    ink = QColor(theme.BLACK if kind in ("atencao", "ideia") else "#FFFFFF")

    def at(x, y):
        return center + QPointF(x * radius, y * radius)

    painter.setPen(QPen(QColor("#FFFFFF"), max(2.0, radius * 0.1)))
    painter.setBrush(color)
    if kind == "atencao":
        painter.drawPolygon(QPolygonF([at(0, -1.05), at(1.1, 0.85), at(-1.1, 0.85)]))
    else:
        painter.drawEllipse(center, radius, radius)
    line = QPen(ink, radius * 0.22, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(line)
    painter.setBrush(Qt.NoBrush)
    if kind == "errado":
        painter.drawLine(at(-0.38, -0.38), at(0.38, 0.38))
        painter.drawLine(at(0.38, -0.38), at(-0.38, 0.38))
    elif kind == "atencao":
        painter.drawLine(at(0, -0.35), at(0, 0.2))
        painter.drawPoint(at(0, 0.55))
    elif kind == "duvida":
        hook = QPainterPath(at(-0.3, -0.25))
        hook.cubicTo(at(-0.25, -0.7), at(0.4, -0.65), at(0.32, -0.2))
        hook.cubicTo(at(0.28, 0.02), at(0, 0.0), at(0, 0.22))
        painter.drawPath(hook)
        painter.drawPoint(at(0, 0.55))
    elif kind == "ideia":
        painter.drawEllipse(at(0, -0.18), radius * 0.36, radius * 0.36)
        painter.drawLine(at(-0.16, 0.34), at(0.16, 0.34))
        painter.drawLine(at(-0.1, 0.57), at(0.1, 0.57))
    elif kind == "amei":
        heart = QPainterPath(at(0, 0.52))
        heart.cubicTo(at(-0.85, -0.05), at(-0.45, -0.75), at(0, -0.25))
        heart.cubicTo(at(0.45, -0.75), at(0.85, -0.05), at(0, 0.52))
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(theme.RED))
        painter.drawPath(heart)
    else:
        painter.drawPolyline([at(-0.45, 0.02), at(-0.12, 0.34), at(0.48, -0.32)])


def stamp_radius(width):
    return 10 + width * 2.0


def balloon_font(width):
    font = QFont()
    font.setPixelSize(12 + width)
    font.setBold(True)
    return font


def balloon_box(center, text, width):
    metrics = QFontMetricsF(balloon_font(width))
    size = metrics.boundingRect(QRectF(0, 0, BALLOON_WIDTH, 4000), Qt.TextWordWrap, text or "...")
    box = QRectF(0, 0, max(size.width(), 30) + 24, size.height() + 16)
    box.moveCenter(center)
    return box


def cursor_polygon(tip, scale=1.0):
    return QPolygonF([tip + QPointF(x, y) * scale for x, y in CURSOR])


def paint_all(painter, shapes, bounds):
    lit = QPainterPath()
    lit.setFillRule(Qt.WindingFill)
    for shape in shapes:
        if shape.tool == "holofote" and len(shape.points) > 1:
            lit.addRect(QRectF(shape.points[0], shape.points[-1]).normalized())
    if not lit.isEmpty():
        dark = QPainterPath()
        dark.addRect(QRectF(bounds))
        painter.fillPath(dark.subtracted(lit.simplified()), QColor(0, 0, 0, 150))
    for shape in shapes:
        shape.paint(painter)


@dataclass
class Shape:
    tool: str
    color: QColor
    points: list = field(default_factory=list)
    text: str = ""
    width: int = DEFAULT_WIDTH
    source: QPixmap | None = None

    def drag_to(self, point):
        if self.tool in ("caneta", "marcador"):
            self.points.append(point)
        else:
            self.points[1:] = [point]

    def moved(self, delta):
        return replace(self, points=[point + delta for point in self.points])

    def area(self):
        path = QPainterPath()
        if not self.points:
            return path
        start, end = self.points[0], self.points[-1]
        if self.tool == "numero":
            radius = 9 + self.width * 1.5
            path.addEllipse(start, radius, radius)
        elif self.tool == "balao":
            path.addRect(balloon_box(end, self.text, self.width))
        elif self.tool == "carimbo":
            radius = stamp_radius(self.width)
            path.addEllipse(start, radius, radius)
        elif self.tool == "ponteiro":
            path.addPolygon(cursor_polygon(start))
        elif self.tool == "texto":
            font = QFont()
            font.setPixelSize(12 + self.width * 2)
            font.setBold(True)
            metrics = QFontMetricsF(font)
            path.addRect(QRectF(start.x(), start.y(), metrics.horizontalAdvance(self.text), metrics.height()))
        elif self.tool in ("tarja", "borrar", "holofote"):
            path.addRect(QRectF(start, end).normalized())
        elif self.tool in SHAPE_NAMES:
            path = outline(self.tool, QRectF(start, end).normalized())
        else:
            line = QPainterPath(start)
            for point in self.points[1:]:
                line.lineTo(point)
            stroker = QPainterPathStroker()
            stroker.setWidth(max(GRAB, self.width * (5 if self.tool == "marcador" else 1)))
            stroker.setCapStyle(Qt.RoundCap)
            path = stroker.createStroke(line)
            path.setFillRule(Qt.WindingFill)
        return path

    def hit(self, point):
        area = self.area()
        if area.contains(point):
            return True
        stroker = QPainterPathStroker()
        stroker.setWidth(GRAB)
        return stroker.createStroke(area).contains(point)

    def paint(self, painter):
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        if self.tool == "texto":
            self._paint_text(painter)
        elif self.tool == "balao":
            self._paint_balloon(painter)
        elif self.tool == "carimbo":
            paint_stamp(painter, self.text, self.points[0], stamp_radius(self.width))
        elif self.tool == "ponteiro":
            painter.setPen(QPen(QColor(theme.BLACK), 1))
            painter.setBrush(QColor("#FFFFFF"))
            painter.drawPolygon(cursor_polygon(self.points[0]))
        elif self.tool == "numero":
            self._paint_number(painter)
        elif self.tool == "borrar":
            if len(self.points) > 1:
                self._paint_pixels(painter)
        elif self.tool == "regua":
            if len(self.points) > 1:
                self._paint_ruler(painter)
        elif self.tool != "holofote" and len(self.points) > 1:
            self._paint_stroke(painter)
        painter.restore()

    def _paint_ruler(self, painter):
        start, end = self.points[0], self.points[-1]
        dx, dy = end.x() - start.x(), end.y() - start.y()
        length = math.hypot(dx, dy)
        if length < 1:
            return
        side = QPointF(-dy / length * 7, dx / length * 7)
        for pen in (QPen(QColor(theme.BLACK), 4), QPen(self.color, 2)):
            painter.setPen(pen)
            painter.drawLine(start, end)
            painter.drawLine(start - side, start + side)
            painter.drawLine(end - side, end + side)
        ratio = self.source.devicePixelRatio() if self.source else 1
        text = f"{round(length * ratio)} px"
        font = QFont(painter.font())
        font.setPixelSize(13)
        font.setBold(True)
        painter.setFont(font)
        box = QRectF(0, 0, painter.fontMetrics().horizontalAdvance(text) + 14, 20)
        box.moveCenter((start + end) / 2 + side * 2.4)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(theme.BLACK))
        painter.drawRoundedRect(box, 5, 5)
        painter.setPen(QColor("#FFFFFF"))
        painter.drawText(box, Qt.AlignCenter, text)

    def _paint_text(self, painter):
        font = QFont(painter.font())
        font.setPixelSize(12 + self.width * 2)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(self.color)
        painter.drawText(self.points[0] + QPointF(0, painter.fontMetrics().ascent()), self.text)

    def _paint_balloon(self, painter):
        tip, center = self.points[0], self.points[-1]
        box = balloon_box(center, self.text, self.width)
        bubble = QPainterPath()
        bubble.addRoundedRect(box, 10, 10)
        if not box.contains(tip):
            dx, dy = tip.x() - center.x(), tip.y() - center.y()
            length = math.hypot(dx, dy)
            half = min(box.height() * 0.35, 12)
            side = QPointF(-dy / length * half, dx / length * half)
            tail = QPainterPath()
            tail.addPolygon(QPolygonF([center + side, tip, center - side]))
            tail.closeSubpath()
            bubble = bubble.united(tail)
        painter.setPen(QPen(self.color, 2.5))
        painter.setBrush(QColor("#FFFFFF"))
        painter.drawPath(bubble)
        painter.setFont(balloon_font(self.width))
        painter.setPen(QColor(theme.BLACK))
        painter.drawText(box.adjusted(12, 8, -12, -8), Qt.TextWordWrap | Qt.AlignCenter, self.text or "...")

    def _paint_number(self, painter):
        radius = 9 + self.width * 1.5
        c = self.color
        light = 0.299 * c.red() + 0.587 * c.green() + 0.114 * c.blue() > 150
        ink = QColor(theme.BLACK if light else "#FFFFFF")
        painter.setPen(QPen(ink, 2))
        painter.setBrush(self.color)
        painter.drawEllipse(self.points[0], radius, radius)
        font = QFont(painter.font())
        font.setPixelSize(round(radius * 1.15))
        font.setBold(True)
        painter.setFont(font)
        box = QRectF(self.points[0] - QPointF(radius, radius), self.points[0] + QPointF(radius, radius))
        painter.drawText(box, Qt.AlignCenter, self.text)

    def _paint_pixels(self, painter):
        ratio = self.source.devicePixelRatio()
        box = QRectF(self.points[0], self.points[-1]).normalized().toAlignedRect()
        real = QRectF(box.x() * ratio, box.y() * ratio, box.width() * ratio, box.height() * ratio)
        real = real.toAlignedRect() & self.source.rect()
        if real.isEmpty():
            return
        piece = self.source.copy(real).toImage()
        block = (8 + self.width * 2) * ratio
        small = piece.scaled(max(1, int(real.width() / block)), max(1, int(real.height() / block)),
                             Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        painter.setRenderHint(QPainter.Antialiasing, False)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, False)
        target = QRectF(real.x() / ratio, real.y() / ratio, real.width() / ratio, real.height() / ratio)
        painter.drawImage(target, small, QRectF(small.rect()))

    def _paint_stroke(self, painter):
        start, end = self.points[0], self.points[-1]
        box = QRectF(start, end).normalized()
        if self.tool == "tarja":
            # bloco sólido: desfoque ainda deixa recuperar o texto
            painter.setRenderHint(QPainter.Antialiasing, False)
            painter.fillRect(box.toAlignedRect().adjusted(-1, -1, 1, 1), QColor(theme.BLACK))
            return
        color, width = QColor(self.color), self.width
        if self.tool == "marcador":
            color.setAlpha(100)
            width = self.width * 5
        painter.setPen(QPen(color, width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        if self.tool in ("caneta", "marcador"):
            painter.drawPolyline(QPolygonF(self.points))
        elif self.tool in SHAPE_NAMES:
            painter.drawPath(outline(self.tool, box))
        else:
            painter.drawLine(start, end)
            if self.tool == "seta":
                size = 8 + self.width * 2.5
                angle = math.atan2(end.y() - start.y(), end.x() - start.x())
                wings = [end - QPointF(size * math.cos(angle + s), size * math.sin(angle + s))
                         for s in (0.45, -0.45)]
                painter.setBrush(color)
                painter.drawPolygon(QPolygonF([end, *wings]))
