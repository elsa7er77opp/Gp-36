import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import GP36
import "."

// Live: the picture is the hero; instruments stay calm in one column beside it.
Item {
    id: live
    property var snap: ({})
    readonly property string st: snap.state || "STOP"
    readonly property bool loud: st !== "SAFE"

    RowLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 16

        // ---- picture ----
        ColumnLayout {
            Layout.fillWidth: true; Layout.fillHeight: true
            spacing: 8
            Item {
                Layout.fillWidth: true; Layout.fillHeight: true
                Rectangle { anchors.fill: parent; color: "#000000" }
                VideoItem {
                    id: video
                    anchors.fill: parent; anchors.margins: 16
                    feed: "live"
                    colors: ({"bg": "#000000", "text": "#E7E9EB", "text2": "#A3ACB4", "hazard": Theme.hazardBox, "coco": "#E7E9EB", "line": Theme.line})
                    Component.onCompleted: app.attachLive(video)
                }
                Bezel { anchors.fill: parent; state: live.st }
                Btn {
                    anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 24
                    compact: true; kind: "plain"; iconName: "detach"; hint: "Open the picture in its own window (second screen)"
                    onClicked: win.detach("video")
                    Accessible.name: "Detach picture"
                }
            }
            // state history: height of the mark = state, readable without colour
            Item {
                Layout.fillWidth: true
                Layout.preferredHeight: 36
                Text { id: hl; text: "Last 60 s"; color: Theme.text3; font.family: Theme.fLabel; font.pixelSize: Theme.tCaption; anchors.verticalCenter: parent.verticalCenter }
                Item {
                    id: strip
                    anchors { left: hl.right; leftMargin: 12; right: parent.right; top: parent.top; bottom: parent.bottom }
                    Rectangle { anchors.verticalCenter: parent.verticalCenter; width: parent.width; height: 1; color: Theme.line }
                    Repeater {
                        model: live.snap.history || []
                        Rectangle {
                            readonly property var h: live.snap.history
                            readonly property real t0: live.snap.t - 60
                            readonly property real tEnd: index + 1 < h.length ? h[index + 1][0] : live.snap.t
                            x: Math.max(0, (modelData[0] - t0) / 60 * strip.width)
                            width: Math.max(1, (tEnd - Math.max(modelData[0], t0)) / 60 * strip.width)
                            height: modelData[1] === "STOP" ? 24 : (modelData[1] === "WARNING" ? 14 : 4)
                            anchors.verticalCenter: parent.verticalCenter
                            color: Theme.stateColor(modelData[1])
                        }
                    }
                }
            }
        }

        // ---- instrument column ----
        ColumnLayout {
            Layout.preferredWidth: 340
            Layout.maximumWidth: 340
            Layout.fillHeight: true
            spacing: 0

            Rectangle {
                id: stateBlock
                Layout.fillWidth: true
                Layout.preferredHeight: Math.max(144, word.height + reason.height + 56)
                color: live.st === "SAFE" ? Theme.surface : Theme.stateColor(live.st)
                border.width: live.st === "SAFE" ? 1 : 0
                border.color: Theme.line
                radius: Theme.radius
                Behavior on color { ColorAnimation { duration: Theme.dur } }
                readonly property color ink: live.st === "SAFE" ? Theme.text : (live.st === "STOP" ? "#FFFFFF" : "#17191B")
                Row {
                    id: wordRow
                    x: 20; y: 16
                    spacing: 12
                    StateGlyph { state: live.st; color: live.st === "SAFE" ? Theme.safe : stateBlock.ink; size: 30; anchors.verticalCenter: parent.verticalCenter }
                    Text {
                        id: word
                        text: live.st
                        color: live.st === "SAFE" ? Theme.safe : stateBlock.ink
                        font.family: Theme.fLabel; font.pixelSize: Theme.tState; font.weight: Font.Bold
                        font.letterSpacing: 1
                    }
                }
                Text {
                    id: reason
                    x: 20; anchors.top: wordRow.bottom; anchors.topMargin: 4
                    width: parent.width - 40
                    text: live.snap.reason || ""
                    wrapMode: Text.WordWrap; maximumLineCount: 3; elide: Text.ElideRight
                    color: stateBlock.ink
                    font.family: Theme.fBody; font.pixelSize: Theme.present ? 24 : 17
                }
            }
            Item { Layout.preferredHeight: 8 }
            Text {
                text: live.snap.latched ? (live.snap.perception && live.snap.perception !== "-" ? "Perception says " + live.snap.perception + ". " : "No perception result. ") + "STOP is latched until RESUME."
                                        : "Latch released. STOP stays one key away (Space)."
                color: Theme.text3; font.family: Theme.fBody; font.pixelSize: Theme.tCaption
                Layout.fillWidth: true; wrapMode: Text.WordWrap
            }
            Item { Layout.preferredHeight: 4 }
            ListView {
                id: rows
                Layout.fillWidth: true; Layout.fillHeight: true
                clip: true
                interactive: contentHeight > height
                model: live.snap.rows || []
                delegate: Readout { width: rows.width - (rows.contentHeight > rows.height ? 14 : 0); row: modelData; implicitHeight: 50 }
                ScrollBar.vertical: ScrollBar { policy: rows.contentHeight > rows.height ? ScrollBar.AlwaysOn : ScrollBar.AlwaysOff }
                snapMode: ListView.SnapToItem
                // more rows below: fade the last visible row instead of cutting it hard
                Rectangle {
                    anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
                    height: 28; visible: !rows.atYEnd
                    gradient: Gradient { GradientStop { position: 0; color: "transparent" } GradientStop { position: 1; color: Theme.bg } }
                }
            }
            Item { Layout.preferredHeight: 8 }
            Btn {
                Layout.fillWidth: true
                compact: true
                iconName: "resume"
                text: live.snap.drive && live.snap.drive.simHub ? "Drive (simulated hub)" : "Drive - locked"
                hint: live.snap.drive ? live.snap.drive.text : ""
                onClicked: drivePop.open()
            }
        }
    }

    Popup {
        id: drivePop
        modal: true
        anchors.centerIn: Overlay.overlay
        width: 420; padding: 24
        background: Rectangle { color: Theme.raised; border.width: 1; border.color: Theme.lineStrong; radius: Theme.radius }
        property bool allowed: live.snap.drive && live.snap.drive.allowed
        Timer {
            interval: 100; repeat: true
            running: drivePop.opened && holdBtn.pressed && drivePop.allowed
            onTriggered: res.text = "Last command: " + app.drive(Math.round(ls.value), Math.round(rs.value))
        }
        contentItem: Column {
            spacing: 12
            Text { text: "Drive"; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: Theme.tSection }
            Text {
                width: 372; wrapMode: Text.WordWrap
                text: live.snap.drive && live.snap.drive.simHub
                      ? "Simulated hub only. Hold the button to send DRIVE; releasing it stops (0.5 s lease). " + (live.snap.drive.allowed ? "" : "Now: " + live.snap.drive.text + ".")
                      : "Locked - needs Ahmed's approval on the bench. With a real hub this program only sends the STOP heartbeat."
                color: Theme.text2; font.family: Theme.fBody; font.pixelSize: Theme.tBody
            }
            Row { spacing: 8; Text { width: 64; text: "Left"; color: Theme.text2; font.family: Theme.fLabel; anchors.verticalCenter: parent.verticalCenter }
                  Slider2 { id: ls; from: -255; to: 255; value: 80; stepSize: 1; enabled: drivePop.allowed; width: 240 }
                  Text { text: Math.round(ls.value); color: Theme.text; font.family: Theme.fNum; anchors.verticalCenter: parent.verticalCenter } }
            Row { spacing: 8; Text { width: 64; text: "Right"; color: Theme.text2; font.family: Theme.fLabel; anchors.verticalCenter: parent.verticalCenter }
                  Slider2 { id: rs; from: -255; to: 255; value: 80; stepSize: 1; enabled: drivePop.allowed; width: 240 }
                  Text { text: Math.round(rs.value); color: Theme.text; font.family: Theme.fNum; anchors.verticalCenter: parent.verticalCenter } }
            Btn { id: holdBtn; kind: "primary"; text: drivePop.allowed ? "Hold to drive" : "Locked"; enabled: drivePop.allowed; width: 372 }
            Text { id: res; text: ""; color: Theme.text3; font.family: Theme.fNum; font.pixelSize: Theme.tCaption }
        }
    }
}
