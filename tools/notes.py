import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from flagra import APP_NAME, VERSION


def section(text, version):
    lines, inside = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            inside = line[3:].strip() == version
        elif inside:
            lines.append(line)
    return "\n".join(lines).strip()


if __name__ == "__main__":
    notes = section((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), VERSION)
    target = ROOT / "dist" / "notes.md"
    target.parent.mkdir(exist_ok=True)
    target.write_text(notes or f"{APP_NAME} {VERSION}", encoding="utf-8")
    print(target.read_text(encoding="utf-8").encode("ascii", "replace").decode())
