# PyInstaller spec for ChabokNevis Pashto.
# Build from the project root:
# pyinstaller packaging/pashtotype.spec

from pathlib import Path

root = Path(SPECPATH).parent

a = Analysis(
    [str(root / "main.py")],
    pathex=[str(root)],
    datas=[
        (str(root / "content"), "content"),
        (str(root / "app" / "resources"), "app/resources"),
        (str(root / "app" / "i18n" / "locales"), "app/i18n/locales"),
    ],
    hiddenimports=[],
    excludes=["tkinter", "matplotlib", "numpy", "pytest"],
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ChabokNevis Pashto",
    console=False,
    icon=str(root / "app" / "resources" / "icons" / "pashtotype.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    name="ChabokNevis Pashto",
)