import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from flagra import VERSION

installer = ROOT / "dist" / "FlagraSetup.exe"
manifest = {"version": VERSION, "sha256": hashlib.sha256(installer.read_bytes()).hexdigest()}
(ROOT / "dist" / "update.json").write_text(json.dumps(manifest), encoding="utf-8")
print(manifest)
