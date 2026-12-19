import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import GP36
import "."

// Sensors: a plotting desk. Toolbar, stacked plots on one time axis, cursor read-out.
Item {
    id: page
    property var snap: ({})
    readonly property bool any: (snap.serial && snap.serial.connected) || (snap.hub && snap.hub.connected)
    readonly property var hub: snap.hub || ({})
    readonly property var bat: hub.battery || ({})
    function imuText(side) {
        var i = (page.hub.imu || {})[side]
        if (!i || i.missing === null || i.missing === undefined) return "IMU " + side + "  no samples yet"
        if (i.silent) return "IMU " + side + "  NO SAMPLES for " + i.silent
        if (i.missing) return "IMU " + side + "  MISSING since " + i.since + " (" + i.for + ")"
        return "IMU " + side + "  ok" + (i.drops ? "  (dropped " + i.drops + "x, back " + i.since + ")" : "")
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 12
        RowLayout {
            Layout.fillWidth: true
            spacing: 16
            Text { text: "Sensors"; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: Theme.tSection }
            Seg {
                value: desk.board
                options: [{v: "serial", t: "Sensor board (serial)"}, {v: "hub", t: "Hub (UDP)"}]
                onPicked: function(v) { desk.board = v }
            }
            Seg {
                value: desk.windowS
                options: [{v: 10, t: "10 s"}, {v: 30, t: "30 s"}, {v: 120, t: "2 min"}, {v: 300, t: "5 min"}]
                onPicked: function(v) { desk.windowS = v }
            }
            Btn {
                compact: true
                iconName: desk.paused ? "play" : "pause"
                text: desk.paused ? "Follow live" : "Pause"
                hint: "Pause to read a moment; drag on a plot to select a time range"
                onClicked: { if (!desk.paused) { desk.tEnd = page.snap.t; desk.paused = true } else { desk.paused = false; desk.tEnd = -1 } }
            }
            Btn {
                compact: true
                iconName: "export"
                text: "Export selection"
                hint: "CSV of all six plots for the selected range (drag on a plot), or the visible window"
                onClicked: {
                    var s = desk.selection()
                    var t1 = desk.tEnd >= 0 ? desk.tEnd : page.snap.t
                    if (!s) s = [t1 - desk.windowS, t1]
                    app.exportSelection(desk.allChannels(), s[0], s[1])
                }
            }
            Item { Layout.fillWidth: true }
            Btn { compact: true; kind: "quiet"; iconName: "detach"; hint: "Plots in their own window"; onClicked: win.detach("plots") }
        }
        // hub status in words (display only): state + reasons, battery approx., IMU MISSING with the time
        Flow {
            Layout.fillWidth: true
            visible: !!page.hub.connected
            spacing: 24
            Text { text: "Hub " + (page.hub.stateText || "-"); color: Theme.text; font.family: Theme.fNum; font.pixelSize: Theme.tCaption + 1
                   opacity: page.hub.stale ? 0.45 : 1 }
            Text { text: "Battery " + (page.bat.text || "-") + (page.bat.pct !== null && page.bat.pct !== undefined ? " approx." : "")
                         + (page.bat.level === "alert" ? "  VERY LOW" : (page.bat.level === "warn" ? "  LOW" : ""))
                   color: page.bat.level === "alert" ? Theme.stop : (page.bat.level === "warn" ? Theme.warn : Theme.text)
                   font.bold: page.bat.level === "alert" || page.bat.level === "warn"
                   font.family: Theme.fNum; font.pixelSize: Theme.tCaption + 1 }
            Repeater {
                model: ["L", "R"]
                Text { text: page.imuText(modelData)
                       readonly property bool miss: !!((page.hub.imu || {})[modelData] || {}).missing || !!((page.hub.imu || {})[modelData] || {}).silent
                       color: Theme.text; font.bold: miss
                       font.family: Theme.fNum; font.pixelSize: Theme.tCaption + 1 }
            }
        }
        Slider2 {
            Layout.fillWidth: true
            visible: desk.paused
            from: Math.max(desk.windowS, 0); to: Math.max(desk.windowS + 1, page.snap.t || 1)
            value: desk.tEnd
            onMoved: desk.tEnd = value
        }
        Item {
            Layout.fillWidth: true; Layout.fillHeight: true
            Rectangle { anchors.fill: parent; color: Theme.surface; border.width: 1; border.color: Theme.line; radius: Theme.radius }
            PlotDesk { id: desk; anchors.fill: parent; anchors.margins: 8; snap: page.snap; visible: page.any }
            EmptyState {
                anchors.fill: parent
                visible: !page.any
                icon: "sensors"
                title: "No sensor source"
                body: "Connect the ESP32 DevKit (test03 sketch) on the System page with its COM port, or the hub over UDP. "
                      + "To try the program without hardware, start it with --demo."
            }
        }
        Text {
            Layout.fillWidth: true
            text: desk.readout || "Move over a plot to read values. Missing values break the line; they are never drawn as 0."
            color: Theme.text2
            font.family: Theme.fNum; font.pixelSize: Theme.tCaption
            elide: Text.ElideRight
        }
    }
}
