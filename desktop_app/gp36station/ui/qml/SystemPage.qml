import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."

// System: health, connections, self test, log, settings, crash reports, About.
Item {
    id: page
    property var snap: ({})
    readonly property var sys: pages.system
    readonly property var w: snap.worker || ({})
    readonly property var hello: w.hello || ({})
    property string section: "health"

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 12
        RowLayout {
            spacing: 16
            Text { text: "System"; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: Theme.tSection }
            Seg {
                value: page.section
                options: [{v: "health", t: "Health"}, {v: "connect", t: "Connect"}, {v: "selftest", t: "Self test"}, {v: "log", t: "Log"},
                          {v: "settings", t: "Settings"}, {v: "crash", t: "Crash reports"}, {v: "about", t: "About"}]
                onPicked: function(v) { page.section = v; if (v === "log") logArea.text = page.sys.logText() }
            }
        }
        StackLayout {
            Layout.fillWidth: true; Layout.fillHeight: true
            currentIndex: ["health", "connect", "selftest", "log", "settings", "crash", "about"].indexOf(page.section)

            // ---- health ----
            ColumnLayout {
                spacing: 8
                Repeater {
                    model: page.snap.sources || []
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 16
                        Text { Layout.preferredWidth: 90; text: modelData.name; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: Theme.tLabel }
                        Text { Layout.preferredWidth: 110; text: modelData.state; color: Theme.text; font.bold: modelData.state === "fault" || modelData.state === "stale"; font.family: Theme.fNum; font.pixelSize: Theme.tBody }
                        Text { Layout.preferredWidth: 90; text: modelData.age || ""; color: Theme.text2; font.family: Theme.fNum; font.pixelSize: Theme.tBody }
                        Text { Layout.preferredWidth: 100; text: modelData.simulated ? "SIMULATED" : "live"; color: Theme.text2; font.family: Theme.fLabel; font.pixelSize: Theme.tCaption + 1 }
                        Text { Layout.fillWidth: true; text: (modelData.name === "hub" && page.snap.hub && page.snap.hub.connected ? (modelData.detail || "") + "   " + page.snap.hub.stateText : (modelData.detail || "")); elide: Text.ElideRight; color: Theme.text2; font.family: Theme.fBody; font.pixelSize: Theme.tCaption + 1 }
                    }
                }
                Text { visible: (page.snap.sources || []).length === 0; text: "Nothing connected. Use Connect, or start with --demo."; color: Theme.text2; font.family: Theme.fBody; font.pixelSize: Theme.tBody }
                Rectangle { Layout.fillWidth: true; height: 1; color: Theme.line }
                Text { text: "Detection worker"; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: Theme.tLabel + 2 }
                GridLayout {
                    columns: 2; columnSpacing: 24; rowSpacing: 4
                    Label2 { text: "State" }           Text { text: (page.w.state || "off") + "  " + (page.w.detail || ""); color: Theme.text; font.family: Theme.fNum; font.pixelSize: Theme.tBody; Layout.maximumWidth: 800; elide: Text.ElideRight }
                    Label2 { text: "Device" }          Text { text: (page.hello.device || "-") + (page.hello.cuda === false ? "   (CUDA not visible to the worker)" : ""); color: Theme.text; font.family: Theme.fNum; font.pixelSize: Theme.tBody }
                    Label2 { text: "Python / torch" }  Text { text: (page.hello.python || "-") + " / " + (page.hello.torch || "-"); color: Theme.text; font.family: Theme.fNum; font.pixelSize: Theme.tBody }
                    Label2 { text: "Model profile" }   Text { text: page.hello.config || "-"; color: Theme.text; font.family: Theme.fNum; font.pixelSize: Theme.tCaption + 1 }
                    Label2 { text: "Hazard weights" }  Text { text: page.hello.weights ? page.hello.weights.hazard.join("   sha256 ") : "-"; color: Theme.text; font.family: Theme.fNum; font.pixelSize: Theme.tCaption + 1 }
                    Label2 { text: "COCO weights" }    Text { text: page.hello.weights ? page.hello.weights.coco.join("   sha256 ") : "-"; color: Theme.text; font.family: Theme.fNum; font.pixelSize: Theme.tCaption + 1 }
                    Label2 { text: "Load / warm-up" }  Text { text: page.hello.load_ms ? page.hello.load_ms + " ms / hazard " + page.hello.warm_hazard_ms + " ms, coco " + page.hello.warm_coco_ms + " ms" : "-"; color: Theme.text; font.family: Theme.fNum; font.pixelSize: Theme.tBody }
                    Label2 { text: "Results / restarts" } Text { text: (page.w.results || 0) + " / " + (page.w.restarts || 0); color: Theme.text; font.family: Theme.fNum; font.pixelSize: Theme.tBody }
                    Label2 { text: "Picture on screen p95" } Text { text: page.snap.paintP95 ? page.snap.paintP95.toFixed(1) + " ms after receive" : "-"; color: Theme.text; font.family: Theme.fNum; font.pixelSize: Theme.tBody }
                }
                RowLayout {
                    spacing: 8
                    Btn { kind: "primary"; text: page.w.state === "off" ? "Start worker" : "Restart worker"; onClicked: app.restartWorker() }
                    Text { text: "A dead worker latches STOP. Restart here; RESUME is still needed afterwards."; color: Theme.text3; font.family: Theme.fBody; font.pixelSize: Theme.tCaption }
                }
                Item { Layout.fillHeight: true }
            }

            // ---- connect ----
            ColumnLayout {
                spacing: 12
                RowLayout {
                    spacing: 12
                    Btn { kind: "primary"; iconName: "link"; text: "Connect camera + hub"
                          hint: "Wi-Fi only: camera and hub at the last addresses used. Opens no COM port."
                          onClicked: app.connectAll() }
                    Text { text: "camera " + ((page.snap.remember || {}).camera || "-") + "   hub " + ((page.snap.remember || {}).hub || "-")
                           color: Theme.text2; font.family: Theme.fNum; font.pixelSize: Theme.tBody }
                }
                Rectangle { Layout.fillWidth: true; height: 1; color: Theme.line }
                Text { text: "Sensor board (ESP32 DevKit, test03 sketch, USB serial 115200)"; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: Theme.tLabel + 2 }
                RowLayout {
                    spacing: 8
                    ComboBox { id: port; Layout.preferredWidth: 200; model: app.ports; font.family: Theme.fNum; Accessible.name: "COM port" }
                    Btn { compact: true; text: "Refresh ports"; onClicked: app.refreshPorts() }
                    Btn { compact: true; kind: "primary"; text: "Connect"; enabled: port.currentText !== ""; onClicked: app.connectSerial(port.currentText) }
                    Btn { compact: true; text: "Disconnect"; enabled: !!(page.snap.serial && page.snap.serial.connected); onClicked: app.disconnectSerial() }
                }
                Text { Layout.fillWidth: true; wrapMode: Text.WordWrap; text: "Connect opens the COM port (a bench action: do it when the board is wired and you are at the bench). The Arduino Serial Monitor must be closed. Lines read: " + (page.snap.serial ? page.snap.serial.ok + " good, " + page.snap.serial.bad + " unreadable" : "-")
                       color: Theme.text2; font.family: Theme.fBody; font.pixelSize: Theme.tCaption + 1 }
                Text { Layout.fillWidth: true; elide: Text.ElideRight; text: page.snap.serial && page.snap.serial.tail ? "last line: " + page.snap.serial.tail : ""; color: Theme.text3; font.family: Theme.fNum; font.pixelSize: Theme.tCaption }
                Rectangle { Layout.fillWidth: true; height: 1; color: Theme.line }
                Text { text: "Hub (ESP32 DevKit hub firmware, UDP 5005 / 5006)"; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: Theme.tLabel + 2 }
                RowLayout {
                    spacing: 8
                    Field { id: hubIp; Layout.preferredWidth: 200; text: app.last_hub(); font.family: Theme.fNum }
                    Btn { compact: true; kind: "primary"; text: "Connect"; onClicked: app.connectHub(hubIp.text) }
                    Btn { compact: true; text: "Disconnect"; enabled: !!(page.snap.hub && page.snap.hub.connected); onClicked: app.disconnectHub() }
                }
                Text { Layout.fillWidth: true; text: "Hub state: " + (page.snap.hub ? page.snap.hub.stateText : "-"); color: Theme.text; font.family: Theme.fNum; font.pixelSize: Theme.tBody; elide: Text.ElideRight }
                Text { Layout.fillWidth: true; wrapMode: Text.WordWrap; text: "With a real hub the program sends only the STOP heartbeat. Drive controls stay locked - needs Ahmed's approval on the bench. Bench hub (2026-12-18): esp32_devkit_hub firmware on the iPhone hotspot."
                       color: Theme.text2; font.family: Theme.fBody; font.pixelSize: Theme.tCaption + 1 }
                Rectangle { Layout.fillWidth: true; height: 1; color: Theme.line }
                Btn { compact: true; iconName: "camera"; text: "Camera: go to the Camera page"; onClicked: win.go(2) }
                Item { Layout.fillHeight: true }
            }

            // ---- self test ----
            ColumnLayout {
                spacing: 8
                RowLayout { spacing: 8
                    Btn { kind: "primary"; text: page.sys.running ? "Running..." : "Run self test"; enabled: !page.sys.running; onClicked: page.sys.runSelfTest() }
                    Text { text: "Checks parsers, disk, data folder, STOP latch, every source and the worker. Opens no port."; color: Theme.text3; font.family: Theme.fBody; font.pixelSize: Theme.tCaption + 1 } }
                Repeater {
                    model: page.sys.selfTest
                    RowLayout { spacing: 12
                        Icon { name: modelData.ok ? "check" : "fault"; size: 18; color: Theme.text }
                        Text { Layout.preferredWidth: 200; text: modelData.name; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: Theme.tBody; font.bold: !modelData.ok }
                        Text { Layout.fillWidth: true; text: modelData.detail; color: Theme.text2; font.family: Theme.fNum; font.pixelSize: Theme.tCaption + 1; elide: Text.ElideRight } }
                }
                Item { Layout.fillHeight: true }
            }

            // ---- log ----
            ColumnLayout {
                spacing: 8
                RowLayout { spacing: 8
                    Btn { compact: true; text: "Refresh"; onClicked: logArea.text = page.sys.logText() }
                    Btn { compact: true; text: "Copy"; onClicked: app.copyText(logArea.text) } }
                ScrollView {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    TextArea { id: logArea; readOnly: true; wrapMode: TextArea.NoWrap; color: Theme.text; font.family: Theme.fNum; font.pixelSize: Theme.tCaption
                        selectByMouse: true; background: Rectangle { color: Theme.bg; border.width: 1; border.color: Theme.line } }
                }
            }

            // ---- settings ----
            Flickable {
                contentHeight: setCol.implicitHeight
                clip: true
                ScrollBar.vertical: ScrollBar {}
                ColumnLayout {
                    id: setCol
                    width: parent.width - 16
                    spacing: 10
                    Label2 { text: "Theme" }
                    Seg { value: Theme.dark ? "dark" : "light"; options: [{v: "dark", t: "Dark (bench at night)"}, {v: "light", t: "Light (presentation)"}]
                          onPicked: function(v) { if ((v === "dark") !== Theme.dark) win.toggleTheme() } }
                    Label2 { text: "Size of everything (applies after restart)" }
                    Seg { value: app.settings.scale || 1.0; options: [{v: 1.0, t: "100 %"}, {v: 1.25, t: "125 %"}, {v: 1.5, t: "150 %"}, {v: 1.75, t: "175 %"}, {v: 2.0, t: "200 %"}]
                          onPicked: function(v) { app.setSetting("scale", v) } }
                    Label2 { text: "Motion" }
                    Seg { value: Theme.reduceMotion; options: [{v: false, t: "Normal"}, {v: true, t: "Reduce motion"}]
                          onPicked: function(v) { Theme.reduceMotion = v; app.setSetting("reduce_motion", v) } }
                    Label2 { text: "Wheel for speed in m/s (empty = show counts/s)" }
                    RowLayout { spacing: 8
                        Field { Layout.preferredWidth: 160; placeholderText: "diameter mm"; text: app.settings.wheel_diameter_mm || ""; validator: DoubleValidator { bottom: 1 }
                                onEditingFinished: app.setSetting("wheel_diameter_mm", text === "" ? null : parseFloat(text)) }
                        Field { Layout.preferredWidth: 160; placeholderText: "slots per turn"; text: app.settings.encoder_slots || "20"; validator: IntValidator { bottom: 1 }
                                onEditingFinished: app.setSetting("encoder_slots", parseInt(text)) } }
                    Label2 { text: "Detection worker device" }
                    Seg { value: app.settings.device || "auto"; options: [{v: "auto", t: "Auto (GPU if visible)"}, {v: "cpu", t: "CPU"}, {v: "0", t: "GPU 0"}]
                          onPicked: function(v) { app.setSetting("device", v); app.startWorker() } }
                    Label2 { text: "Model profile (read only; the files are not changed)" }
                    RowLayout {
                        spacing: 8
                        ComboBox { id: cfgBox; Layout.preferredWidth: 360; model: page.sys.configs(); font.family: Theme.fNum
                            Component.onCompleted: { var cur = (app.settings.config || "perception/config_card_candidate_laptop.yaml").split("/").pop(); currentIndex = Math.max(0, model.indexOf(cur)) }
                            onActivated: cfgText.text = page.sys.configText(currentText) }
                        Btn { compact: true; text: "Use this profile"; onClicked: page.sys.useConfig(cfgBox.currentText) }
                    }
                    TextArea { id: cfgText; Layout.fillWidth: true; Layout.preferredHeight: 260; readOnly: true; color: Theme.text2; font.family: Theme.fNum; font.pixelSize: Theme.tCaption
                        text: page.sys.configText(cfgBox.currentText || "config_card_candidate_laptop.yaml"); wrapMode: TextArea.NoWrap
                        background: Rectangle { color: Theme.bg; border.width: 1; border.color: Theme.line } }
                    Label2 { text: "Project folder: " + (app.settings.project_root || "-") }
                }
            }

            // ---- crash reports ----
            ColumnLayout {
                spacing: 8
                property var list: page.sys.crashReports()
                Text { text: parent.list.length ? "Crash reports (newest first)" : "No crash reports. If the program fails, a report is written here and STOP is latched first."; color: Theme.text2; font.family: Theme.fBody; font.pixelSize: Theme.tBody }
                Repeater { model: parent.list
                    Text { text: modelData.split(/[\\/]/).pop(); color: Theme.accent; font.family: Theme.fNum; font.pixelSize: Theme.tBody; font.underline: true
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: app.openPath(modelData) } } }
                Item { Layout.fillHeight: true }
            }

            // ---- about ----
            ColumnLayout {
                spacing: 8
                Text { text: "GP36 Station"; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: 40 }
                Text { text: "Version " + app.version(); color: Theme.text2; font.family: Theme.fNum; font.pixelSize: Theme.tBody }
                Text { Layout.preferredWidth: 640; wrapMode: Text.WordWrap; lineHeight: 1.3
                    text: "Ground station of the GP36 graduation project: camera, AI road-hazard detection, sensors, recording, replay and evidence for the GP36 pod.\n\nAhmed Elreefy\nUniversity of Hertfordshire (GAF)"
                    color: Theme.text; font.family: Theme.fBody; font.pixelSize: Theme.tLabel }
                Text { Layout.preferredWidth: 640; wrapMode: Text.WordWrap
                    text: "Built with Qt for Python (PySide6, Qt Quick). Detection uses the project's own perception code and Ultralytics YOLO models in a separate process."
                    color: Theme.text3; font.family: Theme.fBody; font.pixelSize: Theme.tCaption + 1 }
                Item { Layout.fillHeight: true }
            }
        }
    }
}
