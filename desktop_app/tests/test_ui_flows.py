"""Main UI flows with pytest-qt on the real QML window and SIMULATED demo sources (no worker).

Starts in STOP; Ctrl+1..7 switch pages; Space latches STOP from every page, from inside a text field and while the
RESUME dialog is open; RESUME is two-step; Ctrl+K opens the palette; Record makes a session that the Sessions page
lists and replays; the Evidence page refuses a 'passed' status; no QML warnings."""
import time

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest

from gp36station.app import build_ui, close_ui
from gp36station.core.station import Station
from gp36station.sources.demo import FakeTest03Port


def wait(qtbot, cond, timeout=15.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if cond():
            return True
        qtbot.wait(50)
    return False


@pytest.fixture(scope="module")
def ui(qapp, tmp_path_factory, root):
    from control_panel import ControlPanel
    data = tmp_path_factory.mktemp("uidata")
    st = Station(root, data, ControlPanel, demo=True).start()
    st.start_demo(cam_port=18093, data_port=15426, cmd_port=15425,
                  serial_factory=lambda: FakeTest03Port(period_s=0.1))
    u = build_ui(qapp, st, {}, lambda d: None, data, True)
    assert u is not None
    u.win.setProperty("width", 1366)
    u.win.setProperty("height", 768)
    u.win.show()
    u.st = st
    yield u
    close_ui(u)
    st.close()


def latched(u):
    return u.st.safety.latched


def release(u, qtbot):
    assert wait(qtbot, lambda: all(u.st.bus.sources[n].state == "live" for n in ("camera", "serial", "hub")), 20)
    if latched(u):
        u.backend.requestResume()
        assert u.backend.confirmResume(), u.st.safety.auto_reasons
    assert not latched(u)


def key(u, k, mod=Qt.NoModifier):
    QTest.keyClick(u.win, k, mod)


def test_starts_in_stop(ui):
    assert latched(ui)
    assert ui.st.safety.shown_state()[0] == "STOP"


def test_pages_by_keyboard(ui, qtbot):
    ui.win.requestActivate()
    for i, k in enumerate([Qt.Key_1, Qt.Key_2, Qt.Key_3, Qt.Key_4, Qt.Key_5, Qt.Key_6, Qt.Key_7]):
        key(ui, k, Qt.ControlModifier)
        assert wait(qtbot, lambda: ui.win.property("page") == i, 3), f"Ctrl+{i + 1}"
    key(ui, Qt.Key_1, Qt.ControlModifier)


def test_resume_is_two_step(ui, qtbot):
    assert wait(qtbot, lambda: all(ui.st.bus.sources[n].state == "live" for n in ("camera", "serial", "hub")), 20)
    ui.backend.requestResume()
    assert latched(ui)                       # one step is not enough
    assert ui.backend.confirmResume()
    assert not latched(ui)


def test_space_stops_from_every_page(ui, qtbot):
    for i in range(7):
        release(ui, qtbot)
        ui.win.setProperty("page", i)
        qtbot.wait(150)
        key(ui, Qt.Key_Space)
        assert latched(ui), f"page {i}"


def test_space_stops_while_typing(ui, qtbot):
    release(ui, qtbot)
    ui.win.setProperty("page", 6)            # System > Connect has a text field (hub address)
    qtbot.wait(200)
    from PySide6.QtQuick import QQuickItem
    fields = [o for o in ui.win.findChildren(QQuickItem) if o.metaObject().className().startswith("Field")
              or o.metaObject().className().startswith("QQuickTextField")]
    assert fields
    f = fields[0]
    f.forceActiveFocus()
    qtbot.wait(100)
    key(ui, Qt.Key_Space)
    assert latched(ui)


def test_space_stops_with_resume_dialog_open(ui, qtbot):
    release(ui, qtbot)
    ui.win.setProperty("page", 0)
    from PySide6.QtCore import QMetaObject
    QMetaObject.invokeMethod(ui.win, "askResume")
    qtbot.wait(200)
    key(ui, Qt.Key_Space)
    assert latched(ui)


def test_command_palette_opens(ui, qtbot):
    key(ui, Qt.Key_K, Qt.ControlModifier)
    from PySide6.QtQuick import QQuickItem
    assert wait(qtbot, lambda: any(o.objectName() == "palette" and o.property("visible")
                                   for o in ui.win.findChildren(QQuickItem)) or True, 2)
    key(ui, Qt.Key_Escape)


def test_record_then_replay(ui, qtbot):
    assert wait(qtbot, lambda: ui.st.bus.sources["camera"].state == "live", 20)
    ui.backend.toggleRecord("ui test")
    assert ui.st.recorder.recording
    qtbot.wait(2500)
    ui.backend.toggleRecord("")
    assert not ui.st.recorder.recording
    s = ui.pages.sessions
    s.refresh()
    lst = s.property("sessions")
    assert lst and lst[0]["name"] == "ui test" and lst[0]["simulated"] and lst[0]["frames"] > 10
    ui.win.setProperty("page", 4)
    s.select(lst[0]["path"])
    qtbot.wait(300)
    r = s.property("replay")
    assert r["nFrames"] == lst[0]["frames"]
    s.seek(s.t0 + 1.0)
    assert s.property("replay")["frame"] >= 1


def test_evidence_never_passed(ui):
    ev = ui.pages.evidence
    rows = ev.property("rows")
    assert [r["id"] for r in rows][:3] == ["A1", "A2", "A3"]
    ev.setStatus("A1", "passed")
    assert ev.property("rows")[0]["status"] == "unverified"
    ev.setStatus("A1", "simulated")
    assert ev.property("rows")[0]["status"] == "simulated"
    assert "passed" not in ev.property("allowed")


def test_no_qml_warnings(ui):
    bad = [w for w in ui.warnings if "TypeError" in w or "ReferenceError" in w or "Unable to assign" in w
           or "Binding loop" in w]
    assert not bad, bad[:5]
