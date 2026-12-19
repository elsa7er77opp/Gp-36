import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."

// Guided bench tests: pick a test on the left, follow one step at a time, save CSV + plot + one-page PDF.
Item {
    id: page
    property var snap: ({})
    readonly property var ctl: pages.tests
    readonly property var v: ctl.view
    property string kind: "tape"
    readonly property var kinds: [
        {k: "tape", t: "HC-SR04 tape check", d: "20 / 50 / 100 cm, each sensor, 5 s per step. Limit A4: absolute error ≤ 6 cm."},
        {k: "zero", t: "MPU6050 zero offset", d: "Each IMU flat and still for 5 s. Offset from 0 / 0 / 1 g and 0 deg/s."},
        {k: "tilt", t: "MPU6050 tilt check", d: "Known angles from your protractor or wedge. Pitch error."},
        {k: "encoder", t: "Encoder counts per turn", d: "Turn each wheel N full turns by hand. Counts per turn."}]

    RowLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 16

        // ---- test list + options ----
        ColumnLayout {
            Layout.preferredWidth: 320; Layout.maximumWidth: 320; Layout.fillHeight: true
            spacing: 8
            Text { text: "Guided tests"; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: Theme.tSection }
            Repeater {
                model: page.kinds
                AbstractButton {
                    id: kb
                    Layout.fillWidth: true
                    implicitHeight: 76
                    focusPolicy: Qt.StrongFocus
                    hoverEnabled: true
                    onClicked: page.kind = modelData.k
                    Accessible.name: modelData.t
                    background: Rectangle {
                        color: page.kind === modelData.k ? Theme.raised : (kb.hovered ? Theme.surface : "transparent")
                        border.width: 1; border.color: page.kind === modelData.k ? Theme.accent : Theme.line
                        radius: Theme.radius
                        Rectangle { anchors.fill: parent; anchors.margins: -3; color: "transparent"; border.width: 2; border.color: Theme.accent; visible: kb.visualFocus }
                    }
                    contentItem: Column {
                        padding: 12; spacing: 4
                        Text { text: modelData.t; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: Theme.tLabel }
                        Text { text: modelData.d; width: 290; wrapMode: Text.WordWrap; color: Theme.text2; font.family: Theme.fBody; font.pixelSize: Theme.tCaption }
                    }
                }
            }
            Item { Layout.preferredHeight: 4 }
            Label2 { text: "Data from" }
            Seg { id: src; value: "serial"; options: [{v: "serial", t: "Sensor board"}, {v: "hub", t: "Hub"}]; onPicked: function(x) { value = x } }
            GridLayout {
                columns: 2; columnSpacing: 8; rowSpacing: 6
                Layout.fillWidth: true
                Label2 { text: page.kind === "tape" ? "Limit |error| cm" : page.kind === "encoder" ? "Limit counts/turn" : page.kind === "tilt" ? "Limit |error| deg" : "Limit |offset| a (g)" }
                Field { id: lim; Layout.fillWidth: true; text: page.kind === "tape" ? "6" : ""; placeholderText: "typed by Ahmed" }
                Label2 { visible: page.kind === "tilt"; text: "Angles (deg)" }
                Field { id: ang; visible: page.kind === "tilt"; Layout.fillWidth: true; text: "0, 10, 20" }
                Label2 { visible: page.kind === "encoder"; text: "Turns" }
                Field { id: turns; visible: page.kind === "encoder"; Layout.fillWidth: true; text: "5" }
                Label2 { visible: page.kind === "encoder"; text: "Expected / turn" }
                Field { id: exp; visible: page.kind === "encoder"; Layout.fillWidth: true; text: "20" }
                Label2 { visible: page.kind === "zero"; text: "Limit |offset| w (deg/s)" }
                Field { id: limg; visible: page.kind === "zero"; Layout.fillWidth: true; placeholderText: "typed by Ahmed" }
            }
            Btn {
                Layout.fillWidth: true
                kind: "primary"
                text: "Start " + page.kinds.filter(function(x) { return x.k === page.kind })[0].t
                onClicked: {
                    var o = {"source": src.value, "limit": lim.text, "angles": ang.text, "turns": turns.text, "expected": exp.text}
                    if (page.kind === "zero") { o["lim_ax"] = lim.text; o["lim_ay"] = lim.text; o["lim_az"] = lim.text; o["lim_gx"] = limg.text; o["lim_gy"] = limg.text; o["lim_gz"] = limg.text }
                    page.ctl.begin(page.kind, o)
                }
            }
            Item { Layout.fillHeight: true }
        }

        // ---- guided step ----
        Rectangle {
            Layout.fillWidth: true; Layout.fillHeight: true
            color: Theme.surface; border.width: 1; border.color: Theme.line; radius: Theme.radius
            EmptyState {
                anchors.fill: parent
                visible: !page.v.active
                icon: "tests"
                title: "Pick a test and press Start"
                body: "The program asks for one thing at a time, takes 5 s of samples per step and computes mean, spread "
                      + "(sample standard deviation) and error. Limits come from PROJECT_PLAN.md (A4: 6 cm) or are typed by you."
            }
            ColumnLayout {
                visible: !!page.v.active
                anchors.fill: parent; anchors.margins: 24
                spacing: 12
                RowLayout {
                    spacing: 12
                    Text { text: page.v.title || ""; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: Theme.tSection }
                    Mark { visible: !!page.v.simulated; label: "SIMULATED" }
                    Item { Layout.fillWidth: true }
                    Text { text: page.v.done ? "done" : "step " + ((page.v.index || 0) + 1) + " of " + ((page.v.steps || []).length); color: Theme.text2; font.family: Theme.fNum; font.pixelSize: Theme.tBody }
                }
                Text { text: page.v.message || ""; color: Theme.text3; font.family: Theme.fBody; font.pixelSize: Theme.tCaption }
                // step strip: shape tells done / now / todo
                Row {
                    spacing: 6
                    Repeater {
                        model: page.v.steps || []
                        Rectangle {
                            width: 28; height: 6
                            color: modelData.state === "done" ? Theme.text : (modelData.state === "now" ? Theme.accent : "transparent")
                            border.width: 1; border.color: modelData.state === "todo" ? Theme.lineStrong : color
                        }
                    }
                }
                Text {
                    Layout.fillWidth: true; wrapMode: Text.WordWrap
                    text: page.v.text || ""
                    color: Theme.text; font.family: Theme.fBody; font.pixelSize: 20
                }
                RowLayout {
                    spacing: 16
                    visible: !page.v.done
                    Text { text: page.v.live || "-"; color: Theme.text; font.family: Theme.fNum; font.pixelSize: 34 }
                    Item { Layout.fillWidth: true }
                    Btn {
                        kind: "primary"
                        enabled: !page.v.sampling
                        text: page.v.kind === "encoder" ? (page.v.encRunning ? "Stop counting" : "Start counting") : (page.v.sampling ? "Sampling..." : "Sample 5 s")
                        onClicked: page.ctl.sample()
                    }
                    Btn { kind: "quiet"; text: "Skip"; onClicked: page.ctl.skip() }
                }
                Rectangle {
                    visible: !!page.v.sampling
                    Layout.fillWidth: true; height: 4; color: Theme.line
                    Rectangle { width: parent.width * (page.v.progress || 0); height: parent.height; color: Theme.accent }
                }
                // results table
                Rectangle { Layout.fillWidth: true; height: 1; color: Theme.line }
                ListView {
                    id: tbl
                    Layout.fillWidth: true; Layout.fillHeight: true
                    clip: true
                    model: page.v.rows || []
                    header: Row {
                        spacing: 0
                        Repeater { model: page.v.header || []
                            Text { width: tbl.width / Math.max(1, (page.v.header || []).length); text: modelData; color: Theme.text2; font.family: Theme.fLabel; font.pixelSize: Theme.tCaption; elide: Text.ElideRight; height: 28; verticalAlignment: Text.AlignVCenter } }
                    }
                    delegate: Row {
                        Repeater { model: modelData
                            Text { width: tbl.width / Math.max(1, (page.v.header || []).length); text: modelData; color: modelData === "NO" ? Theme.text : Theme.text; font.bold: modelData === "NO"; font.family: Theme.fNum; font.pixelSize: Theme.tCaption + 1; height: 26; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight } }
                    }
                }
                RowLayout {
                    spacing: 8
                    Btn { kind: "primary"; iconName: "export"; text: "Save CSV + plot + PDF"; enabled: (page.v.rows || []).length > 0; onClicked: page.ctl.save() }
                    Btn { kind: "quiet"; text: "New test"; onClicked: page.ctl.reset() }
                    Item { Layout.fillWidth: true }
                    Repeater {
                        model: page.v.saved || []
                        Btn { compact: true; kind: "quiet"; text: modelData.split(/[\\/]/).pop().split(".").pop().toUpperCase(); hint: modelData; onClicked: app.openPath(modelData) }
                    }
                }
            }
        }
    }
}
