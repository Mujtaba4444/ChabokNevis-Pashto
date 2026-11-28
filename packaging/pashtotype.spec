# PyInstaller spec for PashtoType. Build from the project root:
#     pyinstaller packaging/pashtotype.spec
# Produces dist/PashtoType/PashtoType.exe (separate from any other app).
from pathlib import Path

root = Path(SPECPATH).parent  # noqa: F821  (SPECPATH is provided by PyInstaller)

a = Analysis(  # noqa: F821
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
pyz = PYZ(a.pure)  # noqa: F821
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="PashtoType", console=False,  # noqa: F821
          icon=str(root / "app" / "resources" / "icons" / "pashtotype.ico"))
coll = COLLECT(exe, a.binaries, a.datas, name="PashtoType")  # noqa: F821
