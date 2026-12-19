import QtQuick
import QtQuick.Controls.Basic

// Flat instrument button. kind: plain | primary | quiet | stop. Visible focus ring (accent, 2 px).
AbstractButton {
    id: b
    property string kind: "plain"
    property string iconName: ""
    property string hint: ""
    property bool compact: false
    focusPolicy: Qt.StrongFocus
    implicitHeight: compact ? 32 : 40
    implicitWidth: Math.max(implicitHeight, row.implicitWidth + (text ? 32 : 16))
    hoverEnabled: true
    ToolTip.visible: hint !== "" && hovered
    ToolTip.text: hint
    ToolTip.delay: 500

    readonly property color fg: !enabled ? Theme.text3
                              : kind === "primary" ? Theme.onAccent
                              : kind === "stop" ? "#FFFFFF" : Theme.text

    background: Rectangle {
        radius: Theme.radius
        color: b.kind === "primary" ? (b.enabled ? Theme.accent : Theme.line)
             : b.kind === "stop" ? Theme.stop
             : b.down ? Theme.line : (b.hovered ? Theme.raised : (b.kind === "quiet" ? "transparent" : Theme.surface))
        border.width: b.kind === "plain" ? 1 : 0
        border.color: Theme.line
        opacity: b.down && b.kind !== "plain" ? 0.85 : 1
        Rectangle {
            anchors.fill: parent; anchors.margins: -3
            radius: Theme.radius + 2
            color: "transparent"
            border.width: 2
            border.color: Theme.accent
            visible: b.visualFocus
        }
    }
    contentItem: Item {
        implicitWidth: row.implicitWidth; implicitHeight: row.implicitHeight
        Row {
            id: row
            anchors.centerIn: parent
            spacing: 8
            Icon { visible: b.iconName !== ""; name: b.iconName; color: b.fg; size: 18; anchors.verticalCenter: parent.verticalCenter }
            Text {
                visible: b.text !== ""
                text: b.text
                color: b.fg
                font.family: Theme.fLabel
                font.pixelSize: Theme.tBody
                anchors.verticalCenter: parent.verticalCenter
            }
        }
    }
}
