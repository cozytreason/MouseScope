# PyInstaller spec for MouseScope.exe (one-folder build, no console window), same layout as BatteryBar.
# Built automatically by GitHub Actions on each Release, or locally with build.bat.
import os
import re

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))

# One source of truth for the version: src/mousescope/__init__.py
with open(os.path.join(ROOT, "src", "mousescope", "__init__.py"), encoding="utf-8") as _f:
    VERSION = re.search(r'__version__ = "([^"]+)"', _f.read()).group(1)
_parts = tuple(int(x) for x in (VERSION.split(".") + ["0", "0", "0"])[:4])
VERSION_FILE = os.path.join(workpath, "version_info.txt")
os.makedirs(workpath, exist_ok=True)
with open(VERSION_FILE, "w", encoding="utf-8") as _f:
    _f.write(f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={_parts}, prodvers={_parts}, mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', 'cozytreason'),
      StringStruct('FileDescription', 'MouseScope'),
      StringStruct('FileVersion', '{VERSION}'),
      StringStruct('InternalName', 'MouseScope'),
      StringStruct('LegalCopyright', 'Copyright (c) 2026 cozytreason. MIT licence.'),
      StringStruct('OriginalFilename', 'MouseScope.exe'),
      StringStruct('ProductName', 'MouseScope'),
      StringStruct('ProductVersion', '{VERSION}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
""")

a = Analysis(
    [os.path.join(SPECPATH, "mousescope_app.py")],
    pathex=[os.path.join(ROOT, "src")],
    excludes=["tkinter", "unittest", "pytest", "scipy", "matplotlib", "pandas", "IPython", "OpenGL", "gi", "PIL",
              "pyqtgraph.opengl", "PySide6.QtQml", "PySide6.QtQuick",
              "PySide6.QtPdf", "PySide6.QtSql", "PySide6.QtTest", "PySide6.QtConcurrent",
              "PySide6.QtNetwork", "PySide6.QtMultimedia", "PySide6.QtWebEngineCore"],
    datas=[(os.path.join(ROOT, "assets", "mousescope.ico"), "assets"),
           (os.path.join(ROOT, "assets", "mousescope.png"), "assets")],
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
    version=VERSION_FILE,
)
coll = COLLECT(exe, a.binaries, a.datas, name="MouseScope")
