import json


def load(config):
    try:
        saved = json.loads(config.get("favoritos") or "[]")
    except ValueError:
        return set()
    return {path for path in saved if isinstance(path, str)} if isinstance(saved, list) else set()


def toggle(config, path):
    chosen = load(config)
    path = str(path)
    marked = path not in chosen
    chosen.add(path) if marked else chosen.discard(path)
    config.set("favoritos", json.dumps(sorted(chosen)))
    return marked
