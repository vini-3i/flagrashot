from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QFont, QFontMetricsF, QGuiApplication, QImage, QPainter, QPainterPath
from PySide6.QtSvg import QSvgRenderer

ASSETS = Path(__file__).resolve().parent.parent / "flagra" / "assets"

YELLOW, BLACK, RED = "#FFD400", "#111111", "#E10600"
WHITE, GREY = "#FFFFFF", "#8F8F8F"

OUTLINE = f'stroke="{BLACK}" stroke-linejoin="round" stroke-linecap="round"'

MASCOT = f'''<ellipse cx="128" cy="238" rx="76" ry="10" fill="{BLACK}" opacity=".14"/>
<g {OUTLINE} stroke-width="7">
<path d="M128 40C151 40 170 45 185 55L216 27C222 49 219 70 208 85C220 105 225 126 224 151C222 204 184 231 128 231C72 231 34 204 32 151C31 125 37 103 49 84C39 67 37 47 40 25L73 55C89 45 106 40 128 40Z" fill="{YELLOW}"/>
<path d="M128 87C112 66 70 63 57 96C45 130 69 158 99 154C113 152 122 147 128 141C134 147 143 152 157 154C187 158 211 130 199 96C186 63 144 66 128 87Z" fill="{WHITE}"/>
<path d="M114 128Q128 122 142 128L128 148Z" fill="{YELLOW}" stroke-width="5"/>
<path d="M96 162h24l8-13h30l8 13h9q8 0 8 8v41q0 8-8 8H81q-8 0-8-8v-41q0-8 8-8Z" fill="{BLACK}"/>
<circle cx="125" cy="191" r="23" fill="{WHITE}" stroke-width="5"/>
<circle cx="125" cy="191" r="14" fill="{RED}" stroke="none"/>
<circle cx="125" cy="191" r="6" fill="{BLACK}" stroke="none"/>
<rect x="84" y="152" width="19" height="10" rx="3" fill="{RED}" stroke-width="5"/>
<rect x="157" y="171" width="17" height="11" rx="3" fill="{YELLOW}" stroke="none"/>
<path d="M39 147C36 179 52 207 79 210C92 211 94 197 81 193C69 189 62 170 62 150Z" fill="{YELLOW}"/>
<path d="M217 147C220 179 204 207 177 210C164 211 162 197 175 193C187 189 194 170 194 150Z" fill="{YELLOW}"/>
<path d="M99 229q-3 13 7 13t8-12M142 230q-2 12 8 12t7-13" fill="{YELLOW}" stroke-width="5"/>
</g>
<circle cx="94" cy="108" r="19" fill="{BLACK}"/><circle cx="101" cy="101" r="6.5" fill="{WHITE}"/>
<path d="M145 113q17-19 34 0" fill="none" {OUTLINE} stroke-width="8"/>
<path d="M128 56v14M112 60l4 10M144 60l-4 10" fill="none" stroke="{BLACK}" stroke-width="5" stroke-linecap="round"/>'''

ICON = f'''<rect x="6" y="6" width="244" height="244" rx="56" fill="{BLACK}"/>
<path d="M128 83C108 60 76 61 45 37C46 62 40 86 35 109C24 169 66 215 128 215C190 215 232 169 221 109C216 86 210 62 211 37C180 61 148 60 128 83Z" fill="{YELLOW}"/>
<circle cx="88" cy="128" r="28" fill="{BLACK}"/><circle cx="98" cy="118" r="9" fill="{WHITE}"/>
<path d="M143 135q25-30 50 0" fill="none" {OUTLINE} stroke-width="15"/>
<path d="M105 160h46l-23 33Z" fill="{RED}" {OUTLINE} stroke-width="8"/>'''

TOOL_ICONS = {
    "caneta": '<path d="M4 20l1.2-5L15.5 4.7a2.1 2.1 0 0 1 3 0l.8.8a2.1 2.1 0 0 1 0 3L9 18.8ZM13.5 6.8l3.8 3.8"/>',
    "linha": '<path d="M5 19L19 5"/>',
    "seta": '<path d="M5 19L18.5 5.5M9 5h10v10"/>',
    "retangulo": '<rect x="4" y="6" width="16" height="12" rx="1.5"/>',
    "elipse": '<ellipse cx="12" cy="12" rx="9" ry="8"/>',
    "triangulo": '<path d="M12 5l9 14H3Z"/>',
    "losango": '<path d="M12 3l9 9-9 9-9-9Z"/>',
    "estrela": '<path d="M12 3l2.6 5.6 6 .8-4.4 4.2 1.1 6-5.3-3-5.3 3 1.1-6-4.4-4.2 6-.8Z"/>',
    "mover": '<path d="M6 3l12 9-6 1 3 6-3 1.5-3-6.5-3 4Z"/>',
    "lista": '<path d="M5 9l7 7 7-7"/>',
    "marcador": '<path d="M14.5 4l5.5 5.5-8.5 8.5H6v-5.5ZM4 21.5h16"/>',
    "texto": '<path d="M5 8V5h14v3M12 5v14M9 19h6"/>',
    "tarja": f'<rect x="3" y="8" width="18" height="8" rx="1.5" fill="{WHITE}"/>',
    "borrar": f'<g fill="{WHITE}" stroke="none"><path d="M4 4h5v5H4zM15 4h5v5h-5zM9.5 9.5h5v5h-5zM4 15h5v5H4zM15 15h5v5h-5z"/></g>',
    "gravar": f'<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4" fill="{WHITE}" stroke="none"/>',
    "desfazer": '<path d="M9 6L4 11l5 5M4 11h10.5a5.5 5.5 0 0 1 0 11H11"/>',
    "fechar": '<path d="M6 6l12 12M18 6L6 18"/>',
    "numero": '<circle cx="12" cy="12" r="9"/><path d="M10 9.5l2.5-2v9"/>',
    "refazer": '<path d="M15 6l5 5-5 5M20 11H9.5a5.5 5.5 0 0 0 0 11H13"/>',
    "ocultar": '<path d="M12 3l8 3v6c0 5-3.5 7.8-8 9-4.5-1.2-8-4-8-9V6Z"/><path d="M8.5 12h7"/>',
    "ler": '<path d="M4 8V4h4M16 4h4v4M20 16v4h-4M8 20H4v-4M8 9h8M8 12.5h8M8 16h5"/>',
    "conta_gotas": '<path d="M13 7l4 4M15 5.5a2.5 2.5 0 0 1 3.500 3.500l-2 2-3.5-3.500ZM14 9l-8 8-1 3 3-1 8-8"/>',
    "regua": '<path d="M3 17L17 3l4 4L7 21ZM7.5 12.5l2 2M11 9l2 2M14.5 5.5l2 2"/>',
    "holofote": '<circle cx="12" cy="12" r="4"/><path d="M4 8V4h4M16 4h4v4M20 16v4h-4M8 20H4v-4"/>',
    "qr": '<path d="M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h2v2M20 14v6h-6M18 18h2"/>',
    "moldura": '<rect x="3" y="3" width="18" height="18" rx="3"/><rect x="7.5" y="7.5" width="9" height="9" rx="1"/>',
    "link": '<path d="M10 14a4 4 0 0 0 5.700 0l3.600-3.600a4 4 0 0 0-5.700-5.700L12 6.300M14 10a4 4 0 0 0-5.700 0'
            'l-3.600 3.600a4 4 0 0 0 5.700 5.700L12 17.700"/>',
    "fixar": '<path d="M9 4h6M10 4v6l-3 4h10l-3-4V4M12 14v7"/>',
    "balao": '<path d="M4 5h16v11h-9l-5 4v-4H4ZM8 9h8M8 12h5"/>',
    "carimbo": '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l3 3 5-6"/>',
    "mais": f'<g fill="{WHITE}" stroke="none"><circle cx="5" cy="12" r="2"/><circle cx="12" cy="12" r="2"/>'
            '<circle cx="19" cy="12" r="2"/></g>',
    "marca": '<path d="M12 3c-3 4-6 7-6 10a6 6 0 0 0 12 0c0-3-3-6-6-10Z"/><path d="M9.5 14a2.5 2.5 0 0 0 2.5 2.5"/>',
    "inicio": '<path d="M4 11l8-7 8 7M6 9.5V20h12V9.5"/>',
    "prints": '<rect x="4" y="5" width="16" height="14" rx="2"/><path d="M4 16l5-5 4 4 3-3 4 4"/>',
    "ajustes": '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
}


FORM_ICONS = {
    "marcado": (BLACK, '<path d="M5 12.5l4.5 4.5L19 7.5"/>'),
    "abrir": (BLACK, '<path d="M6 9l6 6 6-6"/>'),
}


def line_icon(color, body):
    return (f'<g transform="scale(4)" fill="none" stroke="{color}" stroke-width="2.6" '
            f'stroke-linecap="round" stroke-linejoin="round">{body}</g>')


def document(width, height, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}">\n{body}\n</svg>\n')


def text(content, x, y, size, color, family="Segoe UI Black"):
    font = QFont(family)
    font.setPixelSize(size)
    path = QPainterPath()
    path.addText(x, y, font, content)
    commands, index = [], 0
    while index < path.elementCount():
        element = path.elementAt(index)
        if element.type == QPainterPath.MoveToElement:
            commands.append(f"M{element.x:.1f} {element.y:.1f}")
        elif element.type == QPainterPath.LineToElement:
            commands.append(f"L{element.x:.1f} {element.y:.1f}")
        else:
            points = [path.elementAt(index + i) for i in range(3)]
            commands.append("C" + " ".join(f"{p.x:.1f} {p.y:.1f}" for p in points))
            index += 2
        index += 1
    return f'<path d="{"".join(commands)}Z" fill="{color}"/>', QFontMetricsF(font).horizontalAdvance(content)


def wordmark(x, y, size, first=BLACK, second=RED):
    head, width = text("Flagra", x, y, size, first)
    tail, tail_width = text("Shot", x + width, y, size, second)
    return head + tail, width + tail_width


def place(body, x, y, scale=1.0):
    return f'<g transform="translate({x},{y}) scale({scale})">{body}</g>'


def selection_frame(x, y, width, height):
    handles = "".join(
        f'<rect x="{hx - 8}" y="{hy - 8}" width="16" height="16" rx="3" fill="{WHITE}" '
        f'stroke="{YELLOW}" stroke-width="4"/>'
        for hx in (x, x + width / 2, x + width) for hy in (y, y + height / 2, y + height)
        if not (hx == x + width / 2 and hy == y + height / 2))
    return (f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="none" '
            f'stroke="{YELLOW}" stroke-width="4" stroke-dasharray="13 10"/>{handles}')


def flash_marks(x, y):
    return (f'<path d="M{x} {y}l10-30M{x + 24} {y + 14}l28-22M{x + 30} {y + 42}l32-3" '
            f'fill="none" stroke="{YELLOW}" stroke-width="12" stroke-linecap="round"/>')


def banner():
    title, _ = wordmark(80, 190, 108, WHITE, YELLOW)
    slogan, _ = text("Apertou PrtSc, tá na mão.", 84, 254, 36, WHITE, "Segoe UI Semibold")
    key, _ = text("PrtSc", 107, 320, 24, BLACK, "Segoe UI Bold")
    detail, _ = text("Recorte, risque e mande.", 205, 320, 24, GREY, "Segoe UI")
    return (f'<rect width="1280" height="400" rx="24" fill="{BLACK}"/>'
            f'<path d="M905 0H1256a24 24 0 0 1 24 24v352a24 24 0 0 1-24 24H835Z" fill="{RED}"/>'
            + title + slogan
            + f'<rect x="86" y="292" width="100" height="42" rx="9" fill="{YELLOW}"/>'
              f'<rect x="86" y="288" width="100" height="40" rx="9" fill="{WHITE}"/>'
            + key + detail
            + selection_frame(925, 62, 280, 280)
            + place(MASCOT, 937, 72, 1.02)
            + flash_marks(1185, 62))


def install_header(line="A Flash já está de olho."):
    title, _ = wordmark(138, 72, 46, WHITE, YELLOW)
    slogan, _ = text(line, 140, 104, 19, GREY, "Segoe UI")
    return (f'<rect width="480" height="136" rx="14" fill="#1A1A1A"/>'
            f'<rect x="12" y="12" width="112" height="112" rx="14" fill="{RED}"/>'
            + place(MASCOT, 14, 12, 0.42) + title + slogan)


def logo():
    title, width = wordmark(196, 124, 92)
    return int(196 + width + 24), 180, place(ICON, 14, 18, 0.56) + title


def drawings():
    result = {
        "icon": (256, 256, ICON),
        "mascot": (256, 256, MASCOT),
        "logo": logo(),
        "banner": (1280, 400, banner()),
        "install": (480, 136, install_header()),
        "install_en": (480, 136, install_header("Flash is keeping an eye out.")),
    }
    for name, (color, body) in FORM_ICONS.items():
        result[f"tools/{name}"] = (96, 96, line_icon(color, body))
    star = TOOL_ICONS["estrela"]
    result["tools/favorito"] = (96, 96, place(
        f'<g fill="{YELLOW}" stroke="{YELLOW}" stroke-width="2" stroke-linejoin="round">{star}</g>', 0, 0, 4))
    for name, body in TOOL_ICONS.items():
        result[f"tools/{name}"] = (96, 96, place(
            f'<g fill="none" stroke="{WHITE}" stroke-width="2" stroke-linecap="round" '
            f'stroke-linejoin="round">{body}</g>', 0, 0, 4))
    return result


def render(svg, width, height, target):
    image = QImage(width, height, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    QSvgRenderer(svg.encode()).render(painter, QRectF(0, 0, width, height))
    painter.end()
    if not image.save(str(target)):
        raise SystemExit(f"Não consegui gerar {target}")


def main():
    app = QGuiApplication.instance() or QGuiApplication([])
    (ASSETS / "tools").mkdir(parents=True, exist_ok=True)
    for name, (width, height, body) in drawings().items():
        svg = document(width, height, body)
        render(svg, width, height, ASSETS / f"{name}.png")
        if not name.startswith("tools/"):
            (ASSETS / f"{name}.svg").write_text(svg, encoding="utf-8", newline="\n")
    del app


if __name__ == "__main__":
    main()
