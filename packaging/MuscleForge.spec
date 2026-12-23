# PyInstaller spec -> single-file windowed executable dist/MuscleForge.exe
# Build with:  pyinstaller packaging/MuscleForge.spec --noconfirm
from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[(str(ROOT / "assets"), "assets")],
    hiddenimports=["numpy", "PIL"],
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "scipy", "pandas", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets",
              "PySide6.QtQml", "PySide6.QtQuick", "PySide6.Qt3DCore", "PySide6.QtMultimedia", "PySide6.QtPdf",
              "PySide6.QtSql", "PySide6.QtCharts", "PySide6.QtDataVisualization", "tests"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name="MuscleForge",
    icon=str(ROOT / "assets" / "icon.ico"),
    console=False,            # no terminal window
    upx=False,
    runtime_tmpdir=None,
    disable_windowed_traceback=False,
)
