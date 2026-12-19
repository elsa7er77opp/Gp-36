import QtQuick

// One engraved scale row: label / value (tabular, never jumps) / unit / source and age.
// Missing -> a dash. Stale -> dimmed, shows its age.
Item {
    id: r
    property var row: ({})
    property bool big: false
    implicitHeight: big ? 64 : 52
    implicitWidth: 300
    readonly property bool stale: !!row.stale
    readonly property bool missing: !!row.missing
    // battery level (display only): warn < 20 %, alert < 10 % - colour plus the word, never colour alone
    readonly property string level: row.level || ""
    readonly property color levelColor: level === "alert" ? Theme.stop : (level === "warn" ? Theme.warn : Theme.text)

    Text {
        id: lab
        anchors.left: parent.left; anchors.top: parent.top; anchors.topMargin: 6
        text: r.row.label || ""
        color: Theme.text2
        font.family: Theme.fLabel; font.pixelSize: Theme.tCaption + 1
        elide: Text.ElideRight
        width: parent.width - meta.width - 8
    }
    Text {
        id: meta
        anchors.right: parent.right; anchors.top: parent.top; anchors.topMargin: 7
        text: r.missing ? (r.row.note || "") : ((r.row.source || "") + (r.row.age ? "  " + r.row.age : ""))
        color: r.stale ? Theme.text : Theme.text3
        font.family: Theme.fNum; font.pixelSize: Theme.tCaption - 1
    }
    Row {
        anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.bottomMargin: 6
        spacing: 6
        Text {
            text: r.row.value || "-"
            color: r.missing ? Theme.text3 : r.levelColor
            font.bold: r.level === "alert" || r.level === "warn"
            opacity: r.stale ? 0.45 : 1
            font.family: Theme.fNum; font.pixelSize: r.big ? 30 : Theme.tValue + 2
        }
        Text {
            text: r.row.unit || ""
            color: Theme.text3
            font.family: Theme.fLabel; font.pixelSize: Theme.tCaption + 1
            anchors.baseline: parent.children[0].baseline
        }
        Text {
            visible: r.level === "alert" || r.level === "warn"
            text: r.level === "alert" ? "VERY LOW" : "LOW"
            color: r.levelColor
            font.family: Theme.fLabel; font.pixelSize: Theme.tCaption; font.bold: true
            anchors.baseline: parent.children[0].baseline
        }
        Text {
            visible: r.stale
            text: "old"
            color: Theme.text2
            font.family: Theme.fLabel; font.pixelSize: Theme.tCaption
            anchors.baseline: parent.children[0].baseline
        }
    }
    Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.line }
}
