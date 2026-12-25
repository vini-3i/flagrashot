from pathlib import Path

import PyInstaller.__main__
from PySide6.QtGui import QGuiApplication, QImage

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "flagra" / "assets"


def main():
    work = ROOT / "build"
    work.mkdir(exist_ok=True)
    app = QGuiApplication.instance() or QGuiApplication([])
    icon = work / "flagra.ico"
    if not QImage(str(ASSETS / "icon.png")).save(str(icon)):
        raise SystemExit("Não consegui gerar o ícone.")
    del app
    PyInstaller.__main__.run([
        str(ROOT / "tools" / "flagra.spec"), "--noconfirm", "--clean", "--log-level", "WARN",
        "--distpath", str(ROOT / "dist"), "--workpath", str(work),
    ])


if __name__ == "__main__":
    main()
