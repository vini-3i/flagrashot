# o arquivo vem de fora: caminhos e limpeza automática nunca são importados

import json
import re
from pathlib import Path

from flagra.core.config import CHOICES, DEFAULTS

PORTABLE = ("atalho", "atalho_gif", "formato", "salvar_direto", "copiar_ao_salvar", "notificacoes",
            "verificar_atualizacoes", "atualizar_sozinho", "idioma", "cor", "espessura", "som",
            "ponteiro", "gif_cliques", "gif_teclas", "marca", "marca_texto", "marca_canto")
KEPT_ON_RESET = ("idioma", "marca_texto")
LIMIT = 64 * 1024
APP = "FlagraShot"


def export(config, path):
    data = {"app": APP, "ajustes": {key: config.get(key) for key in PORTABLE}}
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _valid(key, value):
    if type(value) is not type(DEFAULTS[key]):
        return False
    if key in CHOICES:
        return value in CHOICES[key]
    if key == "idioma":
        return value in ("", "pt-BR", "en")
    if key == "cor":
        return bool(re.fullmatch(r"#[0-9A-Fa-f]{6}", value))
    if key == "espessura":
        return 1 <= value <= 40
    if key == "marca_texto":
        return len(value) <= 60
    return True


def load(path):
    with open(path, "rb") as file:
        raw = file.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("grande demais")
    data = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(data, dict) or data.get("app") != APP or not isinstance(data.get("ajustes"), dict):
        raise ValueError("não é um arquivo de ajustes")
    values = {key: value for key, value in data["ajustes"].items()
              if key in PORTABLE and _valid(key, value)}
    if not values:
        raise ValueError("nada para aproveitar")
    return values


def apply(config, values):
    for key, value in values.items():
        config.set(key, value)


def reset(config):
    apply(config, {key: DEFAULTS[key] for key in PORTABLE if key not in KEPT_ON_RESET})
    config.set("limpeza", DEFAULTS["limpeza"])
