import QtQuick
import QtQuick.Window
import QtQuick.Controls.Basic
import QtQuick.Layouts
import GP36
import "."

ApplicationWindow {
    id: win
    title: "GP36 Station"
    width: 1366; height: 768
    minimumWidth: 1180; minimumHeight: 700
    visible: false
    color: Theme.bg
    flags: Qt.Window | Qt.FramelessWindowHint

    property var snap: app.snap
    property int page: 0
    readonly property var navItems: [
        {"name": "Live", "icon": "live"}, {"name": "Sensors", "icon": "sensors"}, {"name": "Camera", "icon": "camera"},
        {"name": "Tests", "icon": "tests"}, {"name": "Sessions", "icon": "sessions"}, {"name": "Evidence", "icon": "evidence"},
        {"name": "System", "icon": "system"}]
    readonly property string st: snap.state || "STOP"
    readonly property bool maximized: visibility === Window.Maximized || visibility === Window.FullScreen

    function go(i) { page = i; app.setSetting("page", i) }
    property int _visBeforePresent: Window.Maximized
    function togglePresent() {
        Theme.present = !Theme.present
        if (Theme.present) { _visBeforePresent = win.visibility; win.showFullScreen(); go(0) }
        else if (_visBeforePresent === Window.Maximized) win.showMaximized()
        else win.showNormal()                       // back to the size it had before
    }
    function toggleTheme() { Theme.dark = !Theme.dark; app.setSetting("theme", Theme.dark ? "dark" : "light") }
    function askResume() { app.requestResume(); resumeDlg.open() }
    // used by the screenshot tour / tests (same actions as the keys)
    function showPalette() { palette.openPalette() }
    function closePopups() { palette.close(); resumeDlg.close() }

    Component.onCompleted: { 
        Theme.dark = (app.setting("theme") || "dark") === "dark"
        Theme.reduceMotion = !!app.setting("reduce_motion")
        page = app.setting("page") || 0
    }
    onClosing: app.saveWindow(win.x, win.y, win.width, win.height, win.maximized)

    Shortcut { sequences: ["Ctrl+1"]; context: Qt.ApplicationShortcut; onActivated: go(0) }
    Shortcut { sequences: ["Ctrl+2"]; context: Qt.ApplicationShortcut; onActivated: go(1) }
    Shortcut { sequences: ["Ctrl+3"]; context: Qt.ApplicationShortcut; onActivated: go(2) }
    Shortcut { sequences: ["Ctrl+4"]; context: Qt.ApplicationShortcut; onActivated: go(3) }
    Shortcut { sequences: ["Ctrl+5"]; context: Qt.ApplicationShortcut; onActivated: go(4) }
    Shortcut { sequences: ["Ctrl+6"]; context: Qt.ApplicationShortcut; onActivated: go(5) }
    Shortcut { sequences: ["Ctrl+7"]; context: Qt.ApplicationShortcut; onActivated: go(6) }
    Shortcut { sequences: ["Ctrl+K"]; context: Qt.ApplicationShortcut; onActivated: palette.openPalette() }
    Shortcut { sequences: ["F11"]; context: Qt.ApplicationShortcut; onActivated: togglePresent() }
    Shortcut { sequences: ["Ctrl+R"]; context: Qt.ApplicationShortcut; onActivated: app.toggleRecord("") }
    Shortcut { sequences: ["Ctrl+T"]; context: Qt.ApplicationShortcut; onActivated: toggleTheme() }
    Shortcut { sequences: ["Ctrl+Shift+R"]; context: Qt.ApplicationShortcut; onActivated: if (snap.latched) askResume() }

    // ---------- frameless window: resize edges ----------
    Repeater {
        model: [ {e: Qt.LeftEdge, c: Qt.SizeHorCursor}, {e: Qt.RightEdge, c: Qt.SizeHorCursor},
                 {e: Qt.TopEdge, c: Qt.SizeVerCursor}, {e: Qt.BottomEdge, c: Qt.SizeVerCursor},
                 {e: Qt.LeftEdge | Qt.TopEdge, c: Qt.SizeFDiagCursor}, {e: Qt.RightEdge | Qt.BottomEdge, c: Qt.SizeFDiagCursor},
                 {e: Qt.RightEdge | Qt.TopEdge, c: Qt.SizeBDiagCursor}, {e: Qt.LeftEdge | Qt.BottomEdge, c: Qt.SizeBDiagCursor} ]
        MouseArea {
            z: 100
            enabled: !win.maximized
            property int ed: modelData.e
            cursorShape: modelData.c
            x: (ed & Qt.RightEdge) ? win.width - 5 : 0
            y: (ed & Qt.BottomEdge) ? win.height - 5 : 0
            width: (ed & (Qt.LeftEdge | Qt.RightEdge)) ? ((ed & (Qt.TopEdge | Qt.BottomEdge)) ? 10 : 5) : win.width
            height: (ed & (Qt.TopEdge | Qt.BottomEdge)) ? ((ed & (Qt.LeftEdge | Qt.RightEdge)) ? 10 : 5) : win.height
            onPressed: win.startSystemResize(ed)
        }
    }

    // ---------- top bar (title bar + state + STOP) ----------
    Rectangle {
        id: top
        anchors { left: parent.left; right: parent.right; top: parent.top }
        height: Theme.present ? 72 : 56
        color: Theme.surface
        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.line }
        DragHandler { target: null; onActiveChanged: if (active) win.startSystemMove() }
        TapHandler { onDoubleTapped: win.maximized ? win.showNormal() : win.showMaximized() }

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 16
            spacing: 16
            Text {
                text: "GP36 Station"
                color: Theme.text
                font.family: Theme.fLabel; font.pixelSize: 18; font.weight: Font.DemiBold
            }
            Mark { visible: !!snap.simulated; label: "SIMULATED" }
            // source health: text + shape, not colour
            Row {
                spacing: 16
                Layout.leftMargin: 8
                Repeater {
                    model: snap.sources || []
                    Row {
                        spacing: 6
                        visible: modelData.state !== "off" || modelData.name === "camera"
                        Rectangle {
                            width: 8; height: 8; anchors.verticalCenter: parent.verticalCenter
                            radius: modelData.state === "live" ? 4 : 0
                            color: modelData.state === "live" ? Theme.text : "transparent"
                            border.width: 1.5; border.color: modelData.state === "off" ? Theme.text3 : Theme.text
                            rotation: modelData.state === "fault" ? 45 : 0
                        }
                        Text {
                            text: modelData.name + "  " + (modelData.state === "live" ? (win.width >= 1400 ? modelData.age : "") : modelData.state)
                            color: modelData.state === "live" ? Theme.text2 : (modelData.state === "off" ? Theme.text3 : Theme.text)
                            font.family: Theme.fNum; font.pixelSize: Theme.tCaption
                            font.bold: modelData.state === "fault" || modelData.state === "stale"
                        }
                    }
                }
            }
            Item { Layout.fillWidth: true }
            // battery (hub, approx.): words + colour, display only - no automatic STOP
            Row {
                spacing: 6
                visible: !!(snap.hub && snap.hub.connected)
                readonly property var b: (snap.hub && snap.hub.battery) || ({})
                Text {
                    text: "Battery " + (parent.b.text || "-") + (parent.b.pct !== undefined && parent.b.pct !== null ? " approx." : "")
                          + (parent.b.level === "alert" ? "  VERY LOW" : (parent.b.level === "warn" ? "  LOW" : ""))
                    color: parent.b.level === "alert" ? Theme.stop : (parent.b.level === "warn" ? Theme.warn : Theme.text2)
                    font.bold: parent.b.level === "alert" || parent.b.level === "warn"
                    opacity: parent.b.stale ? 0.45 : 1
                    font.family: Theme.fNum; font.pixelSize: Theme.tCaption + 1
                    Accessible.name: "Battery " + (parent.b.text || "none")
                }
            }
            Text {
                text: snap.clock || ""
                visible: win.width >= 1400
                color: Theme.text3
                font.family: Theme.fNum; font.pixelSize: Theme.tCaption + 1
            }
            Btn {
                id: recBtn
                iconName: "record"
                compact: true
                text: snap.rec && snap.rec.on ? "REC " + fmtDur(snap.rec.t) : "Record"
                hint: "Record video, detections and telemetry (Ctrl+R)"
                onClicked: app.toggleRecord("")
                function fmtDur(t) { var s = Math.floor(t); return Math.floor(s / 60) + ":" + ("0" + s % 60).slice(-2) }
                Accessible.name: snap.rec && snap.rec.on ? "Stop recording" : "Start recording"
            }
            // compact state (always visible)
            Row {
                spacing: 8
                visible: win.page !== 0 || Theme.present
                StateGlyph { state: win.st; size: Theme.present ? 28 : 20; anchors.verticalCenter: parent.verticalCenter }
                Text {
                    text: win.st
                    color: Theme.stateColor(win.st)
                    font.family: Theme.fLabel; font.pixelSize: Theme.present ? 34 : 22; font.weight: Font.Bold
                    anchors.verticalCenter: parent.verticalCenter
                }
            }
            // STOP / RESUME - always visible
            Btn {
                id: stopBtn
                Layout.preferredHeight: Theme.present ? 56 : 40
                Layout.preferredWidth: Theme.present ? 200 : 150
                kind: snap.latched ? "plain" : "stop"
                iconName: snap.latched ? "resume" : "stop"
                text: snap.latched ? "RESUME..." : "STOP  (Space)"
                hint: snap.latched ? "Two steps: press, then confirm within 5 s" : "Latch STOP (Space, from every screen)"
                onClicked: snap.latched ? win.askResume() : app.stop("button")
                Accessible.name: snap.latched ? "Resume, two steps" : "Stop"
            }
            Row {
                Layout.alignment: Qt.AlignTop
                Repeater {
                    model: [{i: "min", a: 0}, {i: "max", a: 1}, {i: "close", a: 2}]
                    AbstractButton {
                        width: 46; height: 32
                        hoverEnabled: true
                        focusPolicy: Qt.NoFocus
                        background: Rectangle { color: parent.hovered ? (modelData.a === 2 ? Theme.lineStrong : Theme.line) : "transparent" }
                        contentItem: Item { Icon { anchors.centerIn: parent; name: modelData.i; size: 14; color: Theme.text2 } }
                        onClicked: modelData.a === 0 ? win.showMinimized() : (modelData.a === 1 ? (win.maximized ? win.showNormal() : win.showMaximized()) : win.close())
                        Accessible.name: ["Minimise", "Maximise", "Close"][modelData.a]
                    }
                }
            }
        }
    }

    // ---------- nav rail ----------
    Rectangle {
        id: rail
        anchors { left: parent.left; top: top.bottom; bottom: status.top }
        width: Theme.present ? 0 : 84
        visible: !Theme.present
        color: Theme.surface
        Rectangle { anchors.right: parent.right; height: parent.height; width: 1; color: Theme.line }
        Column {
            anchors.top: parent.top; anchors.topMargin: 8
            width: parent.width
            Repeater {
                model: win.navItems
                AbstractButton {
                    width: rail.width - 1; height: 64
                    focusPolicy: Qt.StrongFocus
                    hoverEnabled: true
                    onClicked: win.go(index)
                    Accessible.name: modelData.name
                    background: Rectangle {
                        color: parent.hovered ? Theme.raised : "transparent"
                        Rectangle { visible: win.page === index; width: 3; height: parent.height - 16; anchors.verticalCenter: parent.verticalCenter; color: Theme.accent }
                        Rectangle { anchors.fill: parent; anchors.margins: 4; color: "transparent"; border.width: 2; border.color: Theme.accent; visible: parent.parent.visualFocus }
                    }
                    contentItem: Column {
                        spacing: 4
                        topPadding: 12
                        Icon { anchors.horizontalCenter: parent.horizontalCenter; name: modelData.icon; size: 22; color: win.page === index ? Theme.accent : Theme.text2 }
                        Text {
                            anchors.horizontalCenter: parent.horizontalCenter
                            text: modelData.name
                            color: win.page === index ? Theme.text : Theme.text2
                            font.family: Theme.fLabel; font.pixelSize: Theme.tCaption
                        }
                    }
                }
            }
        }
        Text {
            anchors.bottom: parent.bottom; anchors.bottomMargin: 12
            anchors.horizontalCenter: parent.horizontalCenter
            text: "Ctrl+K"
            color: Theme.text3
            font.family: Theme.fNum; font.pixelSize: 11
            MouseArea { anchors.fill: parent; anchors.margins: -8; onClicked: palette.openPalette() }
        }
    }

    // ---------- pages ----------
    StackLayout {
        id: stack
        anchors { left: rail.right; right: parent.right; top: top.bottom; bottom: status.top }
        currentIndex: win.page
        LivePage { snap: win.snap }
        Loader { active: win.page === 1 || item; sourceComponent: Component { SensorsPage { snap: win.snap } } }
        Loader { active: win.page === 2 || item; sourceComponent: Component { CameraPage { snap: win.snap } } }
        Loader { active: win.page === 3 || item; sourceComponent: Component { TestsPage { snap: win.snap } } }
        Loader { active: win.page === 4 || item; sourceComponent: Component { SessionsPage { snap: win.snap } } }
        Loader { active: win.page === 5 || item; sourceComponent: Component { EvidencePage { snap: win.snap } } }
        Loader { active: win.page === 6 || item; sourceComponent: Component { SystemPage { snap: win.snap } } }
    }

    // ---------- status line ----------
    Rectangle {
        id: status
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        height: 28
        color: Theme.surface
        Rectangle { width: parent.width; height: 1; color: Theme.line }
        Text {
            anchors.left: parent.left; anchors.leftMargin: 16; anchors.verticalCenter: parent.verticalCenter
            width: parent.width * 0.6
            elide: Text.ElideRight
            text: (snap.latched ? "STOP latched: " + (snap.reason || "") : "Perception: " + (snap.perception || "-"))
            color: Theme.text2
            font.family: Theme.fBody; font.pixelSize: Theme.tCaption
        }
        Text {
            anchors.right: parent.right; anchors.rightMargin: 16; anchors.verticalCenter: parent.verticalCenter
            text: "Space STOP   Ctrl+1..7 pages   Ctrl+K commands   F11 presentation   Ctrl+T theme"
            color: Theme.text3
            font.family: Theme.fBody; font.pixelSize: Theme.tCaption
        }
    }

    // ---------- toast ----------
    Rectangle {
        id: toast
        property string msg: ""
        anchors.horizontalCenter: parent.horizontalCenter; anchors.top: parent.top; anchors.topMargin: 92   // below the top bar, never over controls
        width: Math.min(520, tt.implicitWidth + 32); height: 40
        radius: Theme.radius
        color: Theme.raised
        border.width: 1; border.color: Theme.lineStrong
        opacity: msg ? 1 : 0
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: Theme.dur } }
        Text { id: tt; anchors.centerIn: parent; width: parent.width - 32; elide: Text.ElideMiddle; text: toast.msg; color: Theme.text; font.family: Theme.fBody; font.pixelSize: Theme.tBody }
        Timer { id: toastTimer; interval: 3500; onTriggered: toast.msg = "" }
        Connections { target: app; function onToast(m) { toast.msg = m; toastTimer.restart() } }
    }

    // ---------- RESUME confirmation (second step) ----------
    Popup {
        id: resumeDlg
        modal: true
        anchors.centerIn: Overlay.overlay
        width: 460; padding: 24
        closePolicy: Popup.CloseOnEscape
        property int left: 5
        onOpened: { left = 5; tick.start(); yesBtn.forceActiveFocus() }
        onClosed: { tick.stop(); if (snap.resumeArmed) app.cancelResume() }
        Timer { id: tick; interval: 1000; repeat: true; onTriggered: { resumeDlg.left--; if (resumeDlg.left <= 0) resumeDlg.close() } }
        background: Rectangle { color: Theme.raised; border.width: 1; border.color: Theme.lineStrong; radius: Theme.radius }
        contentItem: Column {
            spacing: 16
            Text { text: "Resume?"; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: Theme.tSection }
            Text {
                width: 412; wrapMode: Text.WordWrap
                text: "STOP is released only after this step. Motion still needs a drive command; with a real hub the drive controls stay locked. "
                      + (snap.autoReasons && snap.autoReasons.length ? "A fault is still active: " + snap.autoReasons.join(", ") + " - resume will be refused." : "")
                color: Theme.text2; font.family: Theme.fBody; font.pixelSize: Theme.tBody
            }
            Text { text: "Closes in " + resumeDlg.left + " s.  Space = STOP."; color: Theme.text3; font.family: Theme.fNum; font.pixelSize: Theme.tCaption }
            Row {
                spacing: 8
                Btn { id: yesBtn; kind: "primary"; text: "Yes, resume"; onClicked: { app.confirmResume(); resumeDlg.close() } }
                Btn { text: "No, stay in STOP"; onClicked: resumeDlg.close() }
            }
        }
    }

    CommandPalette { id: palette }

    // detached windows (second screen)
    property var detached: []
    function detach(kind) {
        var c = Qt.createComponent("DetachWindow.qml")
        var w = c.createObject(win, {"kind": kind})
        if (w) { w.show(); detached.push(w) }
    }
}
