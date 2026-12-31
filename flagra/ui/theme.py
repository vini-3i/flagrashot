from PySide6.QtGui import QColor, QPalette

from flagra.core import resources

YELLOW = "#FFD400"
BLACK = "#111111"
RED = "#E10600"
WHITE = "#FFFFFF"

BACKGROUND = BLACK
SIDE = "#0D0D0D"
SURFACE = "#1A1A1A"
RAISED = "#242424"
HOVER = "#303030"
BORDER = "#2A2A2A"
TEXT = "#F5F5F5"
MUTED = "#A3A3A3"
YELLOW_HOVER = "#FFDF3D"

ACCENT = QColor(YELLOW)
ICONS = (resources.ASSETS / "tools").as_posix()

WINDOWS_STYLE = f"""
QDialog, QMessageBox {{ background: {BACKGROUND}; }}
QDialog QLabel, QMessageBox QLabel, QDialog QCheckBox {{ color: {TEXT}; }}
QDialog QPushButton, QMessageBox QPushButton {{
    background: {RAISED}; color: {TEXT}; border: 1px solid {BORDER};
    border-radius: 15px; padding: 7px 20px; min-width: 64px; font-weight: 700;
}}
QDialog QPushButton:hover, QMessageBox QPushButton:hover {{ background: {HOVER}; }}
QDialog QPushButton:focus, QMessageBox QPushButton:focus {{ border-color: {YELLOW}; }}
QDialog QPushButton#primary {{ background: {YELLOW}; color: {BLACK}; border-color: {YELLOW}; }}
QDialog QPushButton#primary:hover {{ background: {YELLOW_HOVER}; }}
QLineEdit, QPlainTextEdit {{
    background: {RAISED}; color: {TEXT}; border: 1px solid {BORDER};
    border-radius: 12px; padding: 8px 12px;
    selection-background-color: {YELLOW}; selection-color: {BLACK};
}}
QLineEdit:focus, QPlainTextEdit:focus {{ border-color: {YELLOW}; }}
QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator {{
    width: 14px; height: 14px; background: {RAISED}; border: 1px solid #444444; border-radius: 4px;
}}
QCheckBox::indicator:focus {{ border-color: {YELLOW}; }}
QCheckBox::indicator:checked {{
    background: {YELLOW}; border-color: {YELLOW}; image: url("{ICONS}/marcado.png");
}}
QMenu {{ background: {SURFACE}; color: {TEXT}; border: 0; padding: 6px; }}
QMenu::item {{ padding: 8px 24px 8px 12px; border-radius: 6px; font-weight: 600; }}
QMenu::icon {{ padding-left: 10px; }}
QMenu::item:selected {{ background: {HOVER}; }}
QMenu::item:disabled {{ color: {MUTED}; }}
QMenu::separator {{ height: 1px; background: {BORDER}; margin: 5px 8px; }}
QSlider::groove:horizontal {{ height: 4px; background: {BORDER}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {YELLOW}; border-radius: 2px; }}
QSlider::handle:horizontal {{ width: 14px; margin: -5px 0; background: {TEXT}; border-radius: 7px; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
QScrollBar::handle:vertical {{ background: #3A3A3A; border-radius: 4px; min-height: 40px; }}
QScrollBar::handle:vertical:hover {{ background: #5A5A5A; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
"""

TOOLBAR_STYLE = f"""
QWidget#toolbar {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 18px; }}
QPushButton {{
    background: transparent; color: {TEXT}; border: 1px solid transparent;
    border-radius: 11px; padding: 5px; font-weight: 600;
}}
QPushButton:hover {{ background: {RAISED}; }}
QPushButton:checked {{ background: {YELLOW}; color: {BLACK}; }}
QFrame#divider {{ background: #4A4A4A; }}
QPushButton#primary {{ background: {YELLOW}; color: {BLACK}; padding: 6px 14px; }}
QPushButton#primary:hover {{ background: {YELLOW_HOVER}; }}
QPushButton#secondary {{ background: {RAISED}; padding: 5px 12px; }}
QPushButton#secondary:hover {{ background: {HOVER}; }}
QPushButton:disabled, QPushButton#primary:disabled, QPushButton#secondary:disabled {{
    background: {RAISED}; color: {MUTED};
}}
"""


def apply(qt):
    from flagra.ui.components.glass import Chrome
    qt.setStyle("Fusion")
    qt.chrome = Chrome(qt)
    qt.installEventFilter(qt.chrome)
    palette = QPalette()
    for role, color in ((QPalette.Window, BACKGROUND), (QPalette.WindowText, TEXT),
                        (QPalette.Base, SURFACE), (QPalette.AlternateBase, RAISED),
                        (QPalette.Text, TEXT), (QPalette.Button, RAISED),
                        (QPalette.ButtonText, TEXT), (QPalette.Highlight, YELLOW),
                        (QPalette.HighlightedText, BLACK), (QPalette.Link, YELLOW),
                        (QPalette.ToolTipBase, SURFACE), (QPalette.ToolTipText, TEXT),
                        (QPalette.PlaceholderText, MUTED)):
        palette.setColor(role, QColor(color))
    qt.setPalette(palette)
    qt.setStyleSheet(WINDOWS_STYLE)
