# PyInstaller spec - folder build "dist/GP36 Station/". Build: build_exe.bat (or)
#   .venv\Scripts\pyinstaller.exe --noconfirm --distpath dist --workpath build build_tools\gp36_station.spec
# Torch / ultralytics are NOT inside: the detection worker runs in the project's main venv.
import os
from pathlib import Path

APP = Path(SPECPATH).resolve().parent
PKG = APP / "gp36station"

datas = [
    (str(PKG / "ui" / "qml"), "gp36station/ui/qml"),
    (str(PKG / "ui" / "icon.ico"), "gp36station/ui"),
    (str(PKG / "ui" / "icon.png"), "gp36station/ui"),
    (str(PKG / "worker" / "perception_worker.py"), "gp36station/worker"),
]

a = Analysis(
    [str(APP / "build_tools" / "launch.py")],
    pathex=[str(APP)],
    binaries=[],
    datas=datas,
    hiddenimports=[
        "gp36station.ui.items", "gp36station.ui.backend", "gp36station.ui.pages", "gp36station.ui.thumbs",
        "gp36station.ui.shots", "gp36station.ui.report", "gp36station.ui.plotdraw",
        "gp36station.sources.fake_camera", "gp36station.sources.demo", "gp36station.sources.serial_src",
        "gp36station.sources.hub_src", "gp36station.sources.camera", "gp36station.worker.client",
        "PySide6.QtQuick", "PySide6.QtQml", "PySide6.QtQuickControls2", "PySide6.QtNetwork", "PySide6.QtWidgets",
        "serial", "serial.tools.list_ports", "psutil", "yaml", "shiboken6",
        # project modules imported at run time from the project folder use only the standard library + these
        "json", "csv", "socket", "struct", "dataclasses", "statistics", "argparse", "typing", "bisect",
    ],
    excludes=["torch", "ultralytics", "tkinter", "matplotlib", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets",
              "PySide6.QtWebEngineQuick", "PySide6.Qt3DCore", "pytest", "pytestqt"],
    noarchive=False,
)
# no web engine in this program: drop it even if the build venv has it (it is not used, ~200 MB)
_web = ("WebEngine", "webengine", "QtWebView", "Qt6WebView", "Qt6Pdf", "QtPdf", "Qt3D", "Qt6Quick3D", "QtQuick3D")
a.binaries = [b for b in a.binaries if not any(w in b[0] for w in _web)]
a.datas = [d for d in a.datas if not any(w in d[0] for w in _web)]
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="GP36 Station",
    icon=str(PKG / "ui" / "icon.ico"),
    version=str(APP / "build_tools" / "version_info.txt"),
    console=False,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="GP36 Station")
