# PyInstaller spec for MouseScope.exe (one-folder build, no console window), same layout as BatteryBar.
# Built automatically by GitHub Actions on each Release, or locally with build.bat.
import os

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))

a = Analysis(
    [os.path.join(SPECPATH, "mousescope_app.py")],
    pathex=[os.path.join(ROOT, "src")],
    excludes=["tkinter", "unittest", "pytest", "scipy", "matplotlib", "pandas", "IPython", "OpenGL", "gi", "PIL",
              "pyqtgraph.opengl", "PySide6.QtQml", "PySide6.QtQuick",
              "PySide6.QtPdf", "PySide6.QtSql", "PySide6.QtTest", "PySide6.QtConcurrent",
              "PySide6.QtNetwork", "PySide6.QtMultimedia", "PySide6.QtWebEngineCore"],
    noarchive=False,
)
# Drop Qt parts MouseScope never uses (smaller file, faster start).
_DROP = ("/translations/", "opengl32sw.dll", "qt6pdf", "qt6qml", "qt6quick", "qt6virtualkeyboard",
         "d3dcompiler", "/qtvirtualkeyboard", "/imageformats/qpdf", "/imageformats/qwebp",
         "/imageformats/qtiff", "/imageformats/qicns", "/imageformats/qtga", "/imageformats/qwbmp",
         "/imageformats/qjpeg", "/imageformats/qgif")


def _keep(entry):
    name = "/" + entry[0].replace("\\", "/").lower()
    return not any(d in name for d in _DROP)


a.binaries = [b for b in a.binaries if _keep(b)]
a.datas = [d for d in a.datas if _keep(d)]

pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="MouseScope",
    console=False,
    upx=False,
    icon=os.path.join(ROOT, "assets", "mousescope.ico"),
    version=os.path.join(SPECPATH, "version_info.txt"),
)
coll = COLLECT(exe, a.binaries, a.datas, name="MouseScope")
