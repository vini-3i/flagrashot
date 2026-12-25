from pathlib import PurePath

MODULES = (
    "_ssl", "_hashlib",
    "_bz2", "_lzma", "_zstd", "_decimal",
    "PIL._avif", "PIL._webp", "PIL._imagingcms", "PIL._imagingmath", "PIL._imagingtk",
    "tkinter",
)

PLUGINS = {
    "platforms": {"qwindows", "qoffscreen"},
    "imageformats": {"qjpeg", "qgif", "qico", "qsvg"},
    "tls": {"qschannelbackend"},
}

UNUSED_FILES = {
    "opengl32sw.dll",
    "libcrypto-3.dll", "libssl-3.dll",
}


def keep(entry):
    path = PurePath(entry[0])
    name = path.name.lower()
    if name in UNUSED_FILES:
        return False
    if name.endswith(".qm"):
        return name == "qtbase_pt_br.qm"
    folder = path.parent.name
    if path.parent.parent.name == "plugins" and folder in PLUGINS:
        return path.stem in PLUGINS[folder]
    return True
