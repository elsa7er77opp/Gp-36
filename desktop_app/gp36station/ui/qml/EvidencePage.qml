import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import QtQuick.Dialogs
import "."

// Evidence: acceptance criteria from PROJECT_PLAN.md. Ahmed sets each status; the program never sets "passed".
Item {
    id: page
    property var snap: ({})
    readonly property var ctl: pages.evidence
    readonly property var perf: snap.perf || ({})
    property string pendingId: ""
    function n0(v) { return v === null || v === undefined ? "-" : v.toFixed(0) }
    function n1(v) { return v === null || v === undefined ? "-" : v.toFixed(1) }

    FileDialog { id: fd; title: "Link a file as evidence"; onAccepted: page.ctl.addFile(page.pendingId, selectedFile.toString()) }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 12
        RowLayout {
            spacing: 16
            Text { text: "Evidence"; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: Theme.tSection }
            Text { Layout.fillWidth: true; wrapMode: Text.WordWrap; text: "Criteria and targets are read from PROJECT_PLAN.md. You set the status. Labels: implemented, tested, simulated, blocked, unverified. Nothing here is marked passed by the program."
                   color: Theme.text2; font.family: Theme.fBody; font.pixelSize: Theme.tCaption + 1 }
        }
        // live measurements beside their targets
        RowLayout {
            spacing: 32
            Repeater {
                model: [
                    {k: "A2  frame-to-decision p95", v: page.n0(page.perf.a2_p95_ms) + " ms", t: "target ≤ 300 ms", n: "last 10 s, from laptop receive; camera delay not included"},
                    {k: "A3  decisions per second", v: page.n1(page.perf.a3_fps), t: "target ≥ 5 FPS", n: "last 10 s, sustained"}]
                Column {
                    spacing: 2
                    Text { text: modelData.k; color: Theme.text2; font.family: Theme.fLabel; font.pixelSize: Theme.tCaption + 1 }
                    Row { spacing: 12
                        Text { text: modelData.v; color: Theme.text; font.family: Theme.fNum; font.pixelSize: 30 }
                        Text { text: modelData.t; color: Theme.text3; font.family: Theme.fLabel; font.pixelSize: Theme.tBody; anchors.baseline: parent.children[0].baseline } }
                    Text { text: modelData.n + (page.snap.simulated ? "  -  SIMULATED sources" : ""); color: Theme.text3; font.family: Theme.fBody; font.pixelSize: Theme.tCaption }
                }
            }
        }
        Rectangle { Layout.fillWidth: true; height: 1; color: Theme.line }
        ListView {
            id: lv
            Layout.fillWidth: true; Layout.fillHeight: true
            clip: true
            spacing: 0
            model: page.ctl.rows
            ScrollBar.vertical: ScrollBar {}
            delegate: Item {
                id: crow
                readonly property var crit: modelData
                width: lv.width - 12
                height: Math.max(84, info.implicitHeight + 20)
                Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.line }
                Text { id: cid; x: 0; y: 12; text: modelData.id; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: 24; font.bold: true; width: 56 }
                Column {
                    id: info
                    x: 64; y: 12
                    width: parent.width - 64 - 470
                    spacing: 4
                    Text { width: parent.width; wrapMode: Text.WordWrap; text: modelData.target.replace(/>=/g, "≥").replace(/<=/g, "≤"); color: Theme.text; font.family: Theme.fBody; font.pixelSize: Theme.tBody }
                    Text { width: parent.width; wrapMode: Text.WordWrap; text: "Evidence needed: " + modelData.evidence; color: Theme.text3; font.family: Theme.fBody; font.pixelSize: Theme.tCaption }
                    Repeater {
                        model: crow.crit.files
                        Row { spacing: 6
                            Text { text: modelData.split(/[\\/]/).pop(); color: Theme.accent; font.family: Theme.fNum; font.pixelSize: Theme.tCaption; font.underline: true
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: app.openPath(modelData) } }
                            Text { text: "unlink"; color: Theme.text3; font.family: Theme.fBody; font.pixelSize: Theme.tCaption
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: page.ctl.removeFile(crow.crit.id, index) } }
                        }
                    }
                }
                Column {
                    x: parent.width - 460; y: 12
                    width: 460; spacing: 6
                    Row {
                        spacing: 0
                        Repeater {
                            model: page.ctl.allowed
                            AbstractButton {
                                id: sb
                                height: 30; width: 92
                                focusPolicy: Qt.StrongFocus
                                hoverEnabled: true
                                readonly property bool on: modelData === crow.crit.status
                                onClicked: page.ctl.setStatus(crow.crit.id, modelData)
                                Accessible.name: modelData
                                background: Rectangle { color: sb.on ? Theme.text : (sb.hovered ? Theme.raised : Theme.surface); border.width: 1; border.color: sb.on ? Theme.text : Theme.line
                                    Rectangle { anchors.fill: parent; anchors.margins: -3; color: "transparent"; border.width: 2; border.color: Theme.accent; visible: sb.visualFocus } }
                                contentItem: Text { text: modelData; color: sb.on ? Theme.bg : Theme.text2; font.family: Theme.fLabel; font.pixelSize: Theme.tCaption; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                            }
                        }
                    }
                    Row {
                        spacing: 6
                        Field { width: 300; height: 32; placeholderText: "note"; text: modelData.note; onEditingFinished: page.ctl.setNote(modelData.id, text) }
                        Btn { compact: true; text: "Link file"; onClicked: { page.pendingId = modelData.id; fd.open() } }
                    }
                }
            }
            EmptyState { anchors.fill: parent; visible: lv.count === 0; title: "PROJECT_PLAN.md not readable"; body: "The criteria table (| A1 | ... |) was not found in the project folder." }
        }
    }
}
