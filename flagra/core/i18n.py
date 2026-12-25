from PySide6.QtCore import QLibraryInfo, QLocale, QTranslator
from PySide6.QtWidgets import QApplication

from flagra.core.english import ENGLISH

LANGUAGES = {"pt-BR": "Português (Brasil)", "en": "English"}
current = "pt-BR"
_qt_translator = None


def system_language():
    return "pt-BR" if QLocale.system().language() == QLocale.Portuguese else "en"


def set_language(code):
    global current
    current = code if code in LANGUAGES else system_language()


def tr(text):
    return ENGLISH.get(text, text) if current == "en" else text


def install_qt_translation():
    global _qt_translator
    app = QApplication.instance()
    if _qt_translator:
        app.removeTranslator(_qt_translator)
        _qt_translator = None
    if current != "pt-BR":
        return True
    translator = QTranslator(app)
    if not translator.load("qtbase_pt_BR", QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
        return False
    app.installTranslator(translator)
    _qt_translator = translator
    return True
