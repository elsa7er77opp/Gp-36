import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import GP36
import "."

// The plotting desk: six stacked plots on one shared time axis.
Item {
    id: desk
    property var snap: ({})
    property string source: "live"          // live | replay
    property string board: "serial"          // serial | hub
    property real windowS: 30
    property bool paused: false
    property real tEnd: -1                   // -1 = follow live time
    property real cursorT: -1
    property int tick: 0
    property string readout: ""
    property var only: []                    // indices of groups to show (empty = all six)
    readonly property string a: board === "serial" ? "68" : "L"
    readonly property string b: board === "serial" ? "69" : "R"
    readonly property string pre: board === "serial" ? "serial" : "hub"
    readonly property var groups: [
        {t: "IMU " + a + " acceleration", u: "g", c: ["imu." + a + ".ax", "imu." + a + ".ay", "imu." + a + ".az"], n: ["ax", "ay", "az"]},
        {t: "IMU " + b + " acceleration", u: "g", c: ["imu." + b + ".ax", "imu." + b + ".ay", "imu." + b + ".az"], n: ["ax", "ay", "az"]},
        {t: "Gyro z", u: "deg/s", c: ["imu." + a + ".gz", "imu." + b + ".gz"], n: [a, b]},
        {t: "Ultrasonic distance", u: "cm", c: [pre + ".us_l", pre + ".us_r"], n: ["left", "right"]},
        {t: "Encoder counts", u: "counts", c: [pre + ".enc_l", pre + ".enc_r"], n: ["left", "right"]},
        {t: "Battery (hub only)", u: "V", c: ["hub.vbat"], n: ["battery"]}
    ]
    function allChannels() { var o = []; for (var i = 0; i < groups.length; i++) o = o.concat(groups[i].c); return o }
    function selection() {
        for (var i = 0; i < rep.count; i++) { var p = rep.itemAt(i); if (p && p.selA >= 0 && p.selB >= 0) return [p.selA, p.selB] }
        return null
    }

    Timer { interval: 66;   // 15 Hz: data arrives at 5-12.5 Hz; keeps frames free for the picture
     repeat: true; running: desk.visible && !desk.paused; onTriggered: desk.tick++ }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0
        Repeater {
            id: rep
            model: desk.only.length ? desk.only.map(function(i) { return desk.groups[i] }) : desk.groups
            PlotItem {
                Layout.fillWidth: true; Layout.fillHeight: true
                source: desk.source
                channels: modelData.c
                names: modelData.n
                title: modelData.t
                unit: modelData.u
                windowS: desk.windowS
                paused: desk.paused
                tEnd: desk.tEnd
                tick: desk.tick
                colors: Theme.plotColors()
                seriesColors: Theme.series
                Binding on cursorT { when: desk.source === "replay"; value: desk.cursorT }
                onCursorChanged: if (readout) desk.readout = title + ":  " + readout
            }
        }
    }
}
