import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import GP36
import "."

// Camera: the shared stream on the left, the controls in one column on the right.
Item {
    id: page
    property var snap: ({})
    readonly property var cam: snap.camera || ({})
    function n1(v) { return v === null || v === undefined ? "-" : v.toFixed(1) }

    RowLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 16
        Item {
            Layout.fillWidth: true; Layout.fillHeight: true
            Rectangle { anchors.fill: parent; color: "#000000" }
            VideoItem {
                id: v
                anchors.fill: parent; anchors.margins: 8
                feed: "live"
                hint: "No camera picture yet. Type the camera address on the right and press Connect."
                colors: ({"bg": "#000000", "text": "#E7E9EB", "text2": "#A3ACB4", "hazard": Theme.hazardBox, "coco": "#E7E9EB", "line": Theme.line})
                Component.onCompleted: app.attachLive(v)
            }
            // running clock for the delay measurement, next to the picture so one photo shows both
            Rectangle {
                visible: delay.visible
                anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.margins: 16
                width: clock.implicitWidth + 32; height: clock.implicitHeight + 16
                color: "#FFFFFF"
                Text {
                    id: clock
                    anchors.centerIn: parent
                    color: "#000000"
                    font.family: Theme.fNum; font.pixelSize: 56; font.bold: true
                    property real ms: 0
                    text: ("0000000" + Math.floor(ms % 1000000)).slice(-7)
                    Timer { interval: 16; repeat: true; running: delay.visible; onTriggered: clock.ms = Date.now() }
                }
            }
        }

        Flickable {
            Layout.preferredWidth: 360; Layout.maximumWidth: 360; Layout.fillHeight: true
            contentHeight: col.implicitHeight
            clip: true
            ScrollBar.vertical: ScrollBar {}
            ColumnLayout {
                id: col
                width: 344
                spacing: 12
                Text { text: "Camera"; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: Theme.tSection }
                Label2 { text: "Address (ESP32-CAM, test05 sketch)" }
                ComboBox {
                    id: addr
                    Layout.fillWidth: true
                    editable: true
                    model: app.settings.camera_addresses || ["192.168.4.1", "172.20.10.2"]
                    font.family: Theme.fNum; font.pixelSize: Theme.tBody
                    Accessible.name: "Camera address"
                    palette.base: Theme.surface; palette.text: Theme.text; palette.button: Theme.raised; palette.buttonText: Theme.text
                    palette.window: Theme.surface; palette.windowText: Theme.text; palette.highlight: Theme.accent
                    palette.highlightedText: Theme.onAccent; palette.dark: Theme.text2; palette.mid: Theme.lineStrong
                }
                Text {
                    Layout.fillWidth: true; wrapMode: Text.WordWrap
                    text: "192.168.4.1 = its own network GP36-CAM.  172.20.10.2 = phone hotspot. The stream is opened once and shared."
                    color: Theme.text3; font.family: Theme.fBody; font.pixelSize: Theme.tCaption
                }
                RowLayout {
                    spacing: 8
                    Btn { kind: "primary"; text: page.cam.connected ? "Reconnect" : "Connect"; iconName: "link"; onClicked: app.connectCamera(addr.editText) }
                    Btn { text: "Disconnect"; enabled: !!page.cam.connected; onClicked: app.disconnectCamera() }
                }
                Rectangle { Layout.fillWidth: true; height: 1; color: Theme.line }
                Label2 { text: "Picture size" }
                Seg {
                    id: size
                    value: page.cam.stat ? page.cam.stat.size : "vga"
                    options: [{v: "qvga", t: "320"}, {v: "cif", t: "400"}, {v: "hvga", t: "480"}, {v: "vga", t: "640"}]
                    onPicked: function(v) { app.cameraSet(v, q.value) }
                }
                Label2 { text: "JPEG quality  " + q.value + "   (8 = best, 40 = smallest)" }
                Slider2 { id: q; Layout.fillWidth: true; from: 8; to: 40; stepSize: 1; value: page.cam.stat ? page.cam.stat.q : 12
                         Accessible.name: "JPEG quality"
                         onPressedChanged: if (!pressed) app.cameraSet("", value) }
                Rectangle { Layout.fillWidth: true; height: 1; color: Theme.line }
                GridLayout {
                    columns: 2; columnSpacing: 16; rowSpacing: 4
                    Label2 { text: "Rate (laptop)" }        Text { text: page.cam.fps ? page.n1(page.cam.fps) + " fps" : "-"; color: page.cam.fps ? Theme.text : Theme.text3; font.family: Theme.fNum; font.pixelSize: page.cam.fps ? Theme.tValue : Theme.tBody }
                    Label2 { text: "Size per frame" }       Text { text: page.cam.kbFrame ? page.n1(page.cam.kbFrame) + " kB" : "-"; color: page.cam.kbFrame ? Theme.text : Theme.text3; font.family: Theme.fNum; font.pixelSize: page.cam.kbFrame ? Theme.tValue : Theme.tBody }
                    Label2 { text: "JPEG decode p50" }      Text { text: page.cam.decodeMs ? page.n1(page.cam.decodeMs) + " ms" : "-"; color: page.cam.decodeMs ? Theme.text : Theme.text3; font.family: Theme.fNum; font.pixelSize: page.cam.decodeMs ? Theme.tValue : Theme.tBody }
                    Label2 { text: "Camera says" }          Text { text: page.cam.stat ? page.n1(page.cam.stat.fps) + " fps, " + page.cam.stat.rssi + " dBm" : "-"; color: Theme.text2; font.family: Theme.fNum; font.pixelSize: Theme.tBody }
                }
                RowLayout {
                    spacing: 8
                    Btn { iconName: "snapshot"; text: "Snapshot"; enabled: !!page.cam.connected; onClicked: app.snapshot() }
                    Btn { iconName: "tests"; text: delay.visible ? "Close delay test" : "Measure delay"; onClicked: delay.visible = !delay.visible }
                }
                // ---- delay wizard ----
                ColumnLayout {
                    id: delay
                    visible: false
                    Layout.fillWidth: true
                    spacing: 8
                    property var pairs: []
                    property var res: ({})
                    function update() { res = pairs.length ? app.delayStats(pairs) : ({}) }
                    Text {
                        Layout.fillWidth: true; wrapMode: Text.WordWrap
                        text: "1. Point the camera at the white clock on this screen.\n2. Take a phone photo that shows the clock AND the live picture.\n3. Type both numbers from the photo. Repeat 5-10 times."
                        color: Theme.text2; font.family: Theme.fBody; font.pixelSize: Theme.tCaption + 1; lineHeight: 1.25
                    }
                    RowLayout {
                        spacing: 8
                        Field { id: scr; Layout.preferredWidth: 120; placeholderText: "screen"; validator: IntValidator { bottom: 0 } }
                        Field { id: pic; Layout.preferredWidth: 120; placeholderText: "in picture"; validator: IntValidator { bottom: 0 } }
                        Btn { compact: true; text: "Add"; enabled: scr.acceptableInput && pic.acceptableInput
                              onClicked: { var p = delay.pairs.slice(); p.push([parseInt(scr.text), parseInt(pic.text)]); delay.pairs = p; scr.text = ""; pic.text = ""; delay.update(); scr.forceActiveFocus() } }
                    }
                    Repeater {
                        model: delay.pairs
                        Text { text: (index + 1) + ".  " + modelData[0] + " - " + modelData[1] + " = " + (modelData[0] - modelData[1]) + " ms"; color: Theme.text; font.family: Theme.fNum; font.pixelSize: Theme.tCaption + 1 }
                    }
                    Text {
                        visible: delay.pairs.length > 0
                        text: "median " + page.n1(delay.res.median) + " ms   spread (IQR) " + page.n1(delay.res.iqr) + " ms\nmin " + page.n1(delay.res.min) + "  max " + page.n1(delay.res.max) + "  n " + (delay.res.n || 0)
                        color: Theme.text; font.family: Theme.fNum; font.pixelSize: Theme.tBody
                    }
                    RowLayout {
                        spacing: 8
                        Btn { compact: true; text: "Save CSV"; enabled: delay.pairs.length > 0; onClicked: app.saveDelay(delay.pairs) }
                        Btn { compact: true; kind: "quiet"; text: "Clear"; onClicked: { delay.pairs = []; delay.update() } }
                    }
                }
            }
        }
    }
}
