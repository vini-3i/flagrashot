import re
import time
from pathlib import Path

from PySide6.QtCore import QFile

# só os nomes que o app cria
OURS = re.compile(r"print_\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}(_\d+)?\.(png|jpe?g|gif)", re.IGNORECASE)
DAY = 86400


def expired(folder, days, now=None, keep=()):
    if days <= 0:
        return []
    limit = (now or time.time()) - days * DAY
    try:
        return [path for path in Path(folder).iterdir()
                if OURS.fullmatch(path.name) and path.is_file() and not path.is_symlink()
                and str(path) not in keep and path.stat().st_mtime < limit]
    except OSError:
        return []


def recycle(paths):
    moved = 0
    for path in paths:
        result = QFile.moveToTrash(str(path))
        moved += bool(result[0] if isinstance(result, tuple) else result)
    return moved
