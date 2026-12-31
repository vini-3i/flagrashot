from pathlib import Path

from PySide6.QtCore import QSettings, QStandardPaths

from flagra.core import hotkeys

HOTKEYS = ("PrtSc", "Ctrl+PrtSc", "Shift+PrtSc", "Ctrl+Shift+S", "Ctrl+Shift+X", "Ctrl+Alt+F")
GIF_HOTKEYS = ("Ctrl+Shift+PrtSc", "Ctrl+Alt+G", hotkeys.OFF)
FORMATS = ("png", "jpg")
SOUND_NAMES = ("windows", "obturador", "toque", "duplo", "arquivo", "nenhum")
CLEANUP = ("nunca", "7", "30", "90")
CORNERS = ("inferior-direito", "inferior-esquerdo", "superior-direito", "superior-esquerdo")
CHOICES = {"formato": FORMATS, "som": SOUND_NAMES, "limpeza": CLEANUP, "marca_canto": CORNERS}
DEFAULTS = {"atalho": "PrtSc", "atalho_gif": "Ctrl+Shift+PrtSc", "pasta": "", "formato": "png", "salvar_direto": False,
            "notificacoes": True, "verificar_atualizacoes": True, "atualizar_sozinho": True,
            "versao_tentada": "", "tentativas": 0, "tentada_em": 0, "versao_vista": "",
            "idioma": "", "selos": "",
            "cor": "#E10600", "espessura": 4, "som": "windows", "som_arquivo": "",
            "limpeza": "nunca", "boas_vindas": False,
            "ponteiro": False, "copiar_ao_salvar": False, "ultima_area": "", "favoritos": "", "links": "", "link_aceito": False, "gif_cliques": False, "gif_teclas": False,
            "marca": False, "marca_texto": "", "marca_logo": "", "marca_canto": "inferior-direito"}


def allowed(key, value):
    if key == "atalho_gif" and value == hotkeys.OFF:
        return True
    if key in ("atalho", "atalho_gif"):
        return hotkeys.parse(value) is not None
    return key not in CHOICES or value in CHOICES[key]


def default_folder():
    # nome antigo de propósito: quem já usava não perde as capturas
    pictures = QStandardPaths.writableLocation(QStandardPaths.PicturesLocation)
    return str(Path(pictures or Path.home()) / "Flagra")


class Config:
    def __init__(self, store=None):
        self.store = store if store is not None else QSettings("Flagra", "Flagra")

    def get(self, key):
        default = DEFAULTS[key]
        try:
            if type(default) is int:
                value = int(self.store.value(key, default))
            else:
                value = self.store.value(key, default, type=type(default))
        except (TypeError, ValueError, RuntimeError):
            value = default
        if key == "pasta" and not value:
            return default_folder()
        if not allowed(key, value):
            return default
        return value

    def set(self, key, value):
        self.store.setValue(key, value)
