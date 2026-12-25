import os
import sys
import traceback
from datetime import datetime
from pathlib import Path

MAX_BYTES = 200 * 1024


def log_path():
    return Path(os.environ["LOCALAPPDATA"]) / "Flagra" / "erros.log"


def write(kind, value, trace):
    try:
        path = log_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        mode = "w" if path.exists() and path.stat().st_size > MAX_BYTES else "a"
        with path.open(mode, encoding="utf-8") as file:
            file.write(f"--- {datetime.now():%Y-%m-%d %H:%M:%S}\n")
            file.write("".join(traceback.format_exception(kind, value, trace)))
    except OSError:
        pass


def install_log():
    previous = sys.excepthook

    def hook(kind, value, trace):
        write(kind, value, trace)
        previous(kind, value, trace)

    sys.excepthook = hook
