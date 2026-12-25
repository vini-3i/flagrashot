from PySide6.QtGui import QColor, QPalette

from flagra.core import resources

YELLOW = "#FFD400"
BLACK = "#111111"
RED = "#E10600"
WHITE = "#FFFFFF"

BACKGROUND = BLACK
SURFACE = "#1A1A1A"
RAISED = "#242424"
HOVER = "#303030"
BORDER = "#2C2C2C"
TEXT = "#F5F5F5"
MUTED = "#8F8F8F"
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
QLineEdit {{
    background: {RAISED}; color: {TEXT}; border: 1px solid {BORDER};
    border-radius: 10px; padding: 5px 10px;
}}
QLineEdit:focus {{ border-color: {YELLOW}; }}
QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator {{
    width: 14px; height: 14px; background: {RAISED}; border: 1px solid #444444; border-radius: 4px;
}}
QCheckBox::indicator:focus {{ border-color: {YELLOW}; }}
QCheckBox::indicator:checked {{
    background: {YELLOW}; border-color: {YELLOW}; image: url("{ICONS}/marcado.png");
}}
QMenu {{ background: {SURFACE}; color: {TEXT}; border: 1px solid {BORDER}; padding: 5px; }}
QMenu::item {{ padding: 7px 24px; border-radius: 6px; }}
QMenu::item:selected {{ background: {RAISED}; }}
QMenu::item:disabled {{ color: {MUTED}; }}
QMenu::separator {{ height: 1px; background: {BORDER}; margin: 5px 8px; }}
QSlider::groove:horizontal {{ height: 4px; background: {BORDER}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {YELLOW}; border-radius: 2px; }}
QSlider::handle:horizontal {{ width: 14px; margin: -5px 0; background: {TEXT}; border-radius: 7px; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {BORDER}; border-radius: 4px; min-height: 30px; }}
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
QPushButton:checked {{ background: {RAISED}; border-color: {YELLOW}; }}
QPushButton#primary {{ background: {YELLOW}; color: {BLACK}; padding: 6px 14px; }}
QPushButton#primary:hover {{ background: {YELLOW_HOVER}; }}
QPushButton#secondary {{ background: {RAISED}; padding: 5px 12px; }}
QPushButton#secondary:hover {{ background: {HOVER}; }}
QPushButton:disabled, QPushButton#primary:disabled, QPushButton#secondary:disabled {{
    background: {RAISED}; color: {MUTED};
}}
"""


def apply(qt):
    qt.setStyle("Fusion")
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
