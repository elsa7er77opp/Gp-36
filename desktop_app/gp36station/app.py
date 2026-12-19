"""GP36 Station entry point.

  GP36 Station.exe                 normal start (nothing connected; connect on the Camera / System pages)
  GP36 Station.exe --demo          SIMULATED sources: HubSim, fake test03 serial feed, fake MJPEG camera
  --no-worker                      do not start the perception worker
  --screens DIR                    screenshot every page into DIR and quit (design pass)
  --smoke N                        visit every page, wait N s, write smoke_result.json, quit (package test)
  --fake-camera ...                (internal) run the SIMULATED camera server process
"""
from __future__ import annotations

import argparse
import faulthandler
import json
import os
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

T_START = time.perf_counter()


def parse(argv):
    ap = argparse.ArgumentParser(prog="GP36 Station")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--no-worker", action="store_true")
    ap.add_argument("--screens", default=None)
    ap.add_argument("--screen-tag", default="")
    ap.add_argument("--smoke", type=float, default=0.0)
    ap.add_argument("--soak", type=float, default=0.0, help="run S seconds, log memory every 10 s, quit")
    ap.add_argument("--soak-out", default=None)
    ap.add_argument("--soak-record", action="store_true", help="record a session during the soak")
    ap.add_argument("--perf", type=float, default=0.0, help="measure UI frame rate / cost for 2 x S seconds, quit")
    ap.add_argument("--perf-out", default=None)
    ap.add_argument("--theme", choices=["dark", "light"], default=None)
    ap.add_argument("--size", default=None, help="WxH window size, e.g. 1366x768")
    ap.add_argument("--scale", type=float, default=None, help="UI scale, 1.0 .. 2.0")
    ap.add_argument("--multi", action="store_true", help="allow a second instance (tests)")
    ap.add_argument("--fake-camera", action="store_true")
    ap.add_argument("--port", type=int, default=8091)
    ap.add_argument("--fps", type=float, default=15.0)
    ap.add_argument("--obstacle", default=None)
    return ap.parse_known_args(argv)[0]


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    a = parse(argv)
    if a.fake_camera:
        from .sources import fake_camera
        fake_camera.main(["--port", str(a.port), "--fps", str(a.fps)] + (["--obstacle", a.obstacle] if a.obstacle else []))
        return 0

    from . import paths
    settings = paths.load_settings()
    scale = a.scale or settings.get("scale") or 1.0
    if abs(float(scale) - 1.0) > 1e-3:
        os.environ["QT_SCALE_FACTOR"] = str(float(scale))
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    # Python-painted items (picture, plots) must paint on the GUI thread: the threaded render loop would call
    # paint() from the render thread and can deadlock on the GIL (seen with grabWindow). Still GPU rendered.
    os.environ.setdefault("QSG_RENDER_LOOP", "basic")

    from PySide6.QtCore import QEvent, QObject, Qt, QTimer, QUrl
    from PySide6.QtGui import QIcon, QKeyEvent
    from PySide6.QtNetwork import QLocalServer, QLocalSocket
    from PySide6.QtQml import QQmlApplicationEngine
    from PySide6.QtWidgets import QApplication, QFileDialog

    app = QApplication(sys.argv[:1])
    app.setApplicationName("GP36 Station")
    app.setOrganizationName("GP36")
    icon_path = Path(__file__).resolve().parent / "ui" / "icon.ico"
    if icon_path.is_file():
        app.setWindowIcon(QIcon(str(icon_path)))

    # ----- single instance -----
    key = "GP36Station-" + os.environ.get("USERNAME", "user")
    server = None
    if not (a.multi or a.screens or a.smoke or a.soak or a.perf):
        sock = QLocalSocket()
        sock.connectToServer(key)
        if sock.waitForConnected(300):
            sock.write(b"raise")
            sock.flush()
            sock.waitForBytesWritten(300)
            return 0
        QLocalServer.removeServer(key)
        server = QLocalServer()
        server.listen(key)

    # ----- project folder (found by itself, or asked once) -----
    root = paths.find_project_root(remembered=settings.get("project_root"))
    if root is None:
        d = QFileDialog.getExistingDirectory(None, "GP36 Station: choose the GP36_AI project folder")
        if d and paths.looks_like_project(Path(d)):
            root = Path(d)
        else:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.critical(None, "GP36 Station", "The GP36_AI project folder was not found. It must contain "
                                 "perception/detectors.py and tools/control_panel.py.")
            return 2
    settings["project_root"] = str(root)
    paths.add_project_to_path(root)
    data = paths.data_dir(root)

    # ----- crash reports -----
    crash_dir = data / "crash"
    crash_dir.mkdir(exist_ok=True)
    fh = open(crash_dir / "faulthandler.log", "a")
    faulthandler.enable(fh)
    if os.environ.get("GP36_DUMP_S"):                 # debugging aid: dump all thread stacks after N s
        faulthandler.dump_traceback_later(float(os.environ["GP36_DUMP_S"]), repeat=False, file=sys.stderr)
    station_ref = {}

    def excepthook(t, v, tb):
        p = crash_dir / f"crash_{datetime.now():%Y%m%d-%H%M%S}.txt"
        text = "".join(traceback.format_exception(t, v, tb))
        try:
            p.write_text(f"GP36 Station crash report\n{datetime.now().isoformat()}\nargs: {argv}\n\n{text}",
                         encoding="utf-8")
        except OSError:
            pass
        st = station_ref.get("st")
        if st is not None:
            try:
                st.safety.stop("crash")
            except Exception:
                pass
        app.gp36_exceptions = getattr(app, "gp36_exceptions", 0) + 1
        sys.__excepthook__(t, v, tb)

    sys.excepthook = excepthook
    import threading
    threading.excepthook = lambda args: excepthook(args.exc_type, args.exc_value, args.exc_traceback)

    from control_panel import ControlPanel          # existing STOP latch (tools/control_panel.py)
    from .core.station import Station

    st = Station(root, data, ControlPanel, demo=a.demo).start()
    station_ref["st"] = st

    if a.theme:
        settings["theme"] = a.theme
    ui = build_ui(app, st, settings, paths.save_settings, data, a.demo)
    if ui is None:
        print("QML failed to load", file=sys.stderr)
        st.close()
        return 3
    engine, win, backend, pages, on_warn = ui.engine, ui.win, ui.backend, ui.pages, ui.on_warn
    if a.size:
        w, h = (int(x) for x in a.size.lower().split("x"))
        win.setProperty("width", w)
        win.setProperty("height", h)
        win.show()
    else:
        g = settings.get("window")
        if g and not g.get("max"):
            win.setX(g["x"]); win.setY(g["y"]); win.setWidth(g["w"]); win.setHeight(g["h"])
            win.show()
        else:
            win.showMaximized()
    win.setProperty("visible", True)

    if server is not None:
        def on_conn():
            c = server.nextPendingConnection()
            win.showNormal() if win.visibility() == 3 else None
            win.raise_()
            win.requestActivate()
            c.disconnectFromServer()
        server.newConnection.connect(on_conn)

    t_window = time.perf_counter() - T_START
    st.bus.event("app", f"window shown {t_window * 1000:.0f} ms after start")
    backend.start_ms = t_window * 1000
    try:                                   # from the moment Windows created the process (includes the exe loader)
        import psutil
        backend.start_ms_process = (time.time() - psutil.Process().create_time()) * 1000
        st.bus.event("app", f"window shown {backend.start_ms_process:.0f} ms after the process started")
    except Exception:
        backend.start_ms_process = None

    def late_start():
        if a.demo:
            import threading
            threading.Thread(target=st.start_demo, daemon=True).start()
        if not a.no_worker:
            backend.startWorker()
    QTimer.singleShot(0, late_start)

    if a.screens:
        from .ui.shots import ScreenTour
        tour = ScreenTour(app, win, backend, Path(a.screens), a.screen_tag, pages)
        QTimer.singleShot(6000 if a.demo else 1500, tour.run)
    if a.smoke:
        from .ui.shots import SmokeTour
        smoke = SmokeTour(app, win, backend, a.smoke, data / "smoke_result.json")
        QTimer.singleShot(1000, smoke.run)

    if a.soak:
        from .ui.shots import SoakRun
        soak = SoakRun(app, win, backend, a.soak, Path(a.soak_out or (data / "soak.json")), record=a.soak_record)
        QTimer.singleShot(15000, soak.run)
    if a.perf:
        from .ui.shots import PerfRun
        perf = PerfRun(app, win, backend, a.perf, Path(a.perf_out or (data / "perf.json")))
        QTimer.singleShot(15000, perf.run)

    rc = app.exec()
    close_ui(ui)
    st.close()
    if server is not None:
        server.close()
    return rc


def build_ui(app, st, settings: dict, save_settings, data: Path, demo: bool):
    """Backend + page controllers + QML window, with Space = STOP everywhere. Used by main() and the UI tests."""
    from types import SimpleNamespace

    from PySide6.QtCore import QEvent, QObject, Qt, QUrl
    from PySide6.QtQml import QQmlApplicationEngine

    from .ui import items  # noqa: F401  (registers VideoItem / PlotItem)
    from .ui.backend import Backend
    from .ui.pages import Pages
    from .ui.thumbs import ThumbProvider

    backend = Backend(st, settings, save_settings, demo=demo)
    pages = Pages(backend, st)

    # Space = STOP from every window, dialog and page (also while typing: the space still types).
    class SpaceStop(QObject):
        def eventFilter(self, obj, ev):
            if ev.type() == QEvent.KeyPress and ev.key() == Qt.Key_Space and not ev.isAutoRepeat():
                backend.stop("space")
                fo = app.focusObject()
                typing = fo is not None and fo.metaObject().className().startswith(("QQuickTextInput", "QQuickTextEdit",
                                                                                    "QQuickTextField", "QQuickTextArea"))
                return not typing
            return False

    filt = SpaceStop(app)
    app.installEventFilter(filt)

    engine = QQmlApplicationEngine()
    qml_log = data / "logs"
    qml_log.mkdir(parents=True, exist_ok=True)
    warnings_seen = []

    def on_warn(ws):
        with open(qml_log / "qml_warnings.log", "a", encoding="utf-8") as f:
            for w in ws:
                warnings_seen.append(w.toString())
                f.write(f"{datetime.now():%H:%M:%S} {w.toString()}\n")
                print("QML:", w.toString(), file=sys.stderr)
    engine.warnings.connect(on_warn)
    qml_dir = Path(__file__).resolve().parent / "ui" / "qml"
    engine.addImportPath(str(qml_dir))
    ctx = engine.rootContext()
    ctx.setContextProperty("app", backend)
    ctx.setContextProperty("pages", pages)
    engine.addImageProvider("thumb", ThumbProvider(data / "sessions"))
    engine.load(QUrl.fromLocalFile(str(qml_dir / "Main.qml")))
    if not engine.rootObjects():
        return None
    win = engine.rootObjects()[0]
    backend.window = win
    return SimpleNamespace(engine=engine, win=win, backend=backend, pages=pages, filt=filt, on_warn=on_warn,
                           warnings=warnings_seen)


def close_ui(ui) -> None:
    """Tear the QML scene down first, so no binding reads the Python controllers while they are freed."""
    import shiboken6
    try:
        ui.engine.warnings.disconnect(ui.on_warn)
    except (RuntimeError, TypeError):
        pass
    for o in ui.engine.rootObjects():
        o.setProperty("visible", False)
    from PySide6.QtCore import QCoreApplication
    QCoreApplication.instance().removeEventFilter(ui.filt)
    shiboken6.delete(ui.engine)


if __name__ == "__main__":
    sys.exit(main())
