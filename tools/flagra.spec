import sys
from pathlib import Path

ROOT = Path(SPECPATH).parent
sys.path.insert(0, SPECPATH)
from enxugar import MODULES, keep

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    datas=[(str(ROOT / "flagra" / "assets"), "flagra/assets")],
    excludes=list(MODULES),
)
a.binaries = [entry for entry in a.binaries if keep(entry)]
a.datas = [entry for entry in a.datas if keep(entry)]

pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name="FlagraSetup",  # não mudar: os apps instalados procuram este nome
    icon=str(ROOT / "build" / "flagra.ico"),
    console=False,
    upx=False,  # UPX faz antivírus desconfiar
)
