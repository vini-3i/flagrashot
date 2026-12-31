import stat
from datetime import datetime
from pathlib import Path

IMAGES = (".png", ".jpg", ".jpeg")
GIF = ".gif"
JPEG_QUALITY = 92


def ensure_folder(folder):
    path = Path(folder)
    try:
        path.mkdir(parents=True, exist_ok=True)
        return path
    except OSError:
        return Path.home()


def new_path(folder, extension):
    base = f"print_{datetime.now():%Y-%m-%d_%H-%M-%S}"
    path = Path(folder) / f"{base}.{extension}"
    number = 2
    while path.exists():
        path = Path(folder) / f"{base}_{number}.{extension}"
        number += 1
    return path


def is_gif(path):
    return Path(path).suffix.lower() == GIF


def recent(folder, limit=5, gifs=True):
    prints = (item for item in _prints(folder) if gifs or not is_gif(item[0]))
    found = sorted(prints, key=lambda item: item[1].st_mtime, reverse=True)
    return [path for path, _ in found[:limit]]


def usage(folder):
    sizes = [info.st_size for _, info in _prints(folder)]
    return len(sizes), sum(sizes)


def _prints(folder):
    try:
        paths = list(Path(folder).iterdir())
    except OSError:
        return
    for path in paths:
        if path.suffix.lower() not in (*IMAGES, GIF):
            continue
        try:
            info = path.stat()
        except OSError:
            continue
        if stat.S_ISREG(info.st_mode):
            yield path, info


def write_image(image, path, extension):
    path = Path(path)
    if path.suffix.lower() not in IMAGES:
        wanted = path.with_name(f"{path.name}.{extension}")
        number = 2
        while wanted.exists():
            wanted = path.with_name(f"{path.name}_{number}.{extension}")
            number += 1
        path = wanted
    quality = -1 if path.suffix.lower() == ".png" else JPEG_QUALITY
    return path if image.save(str(path), None, quality) else None
