import QtQuick
import QtQuick.Controls.Basic

// Segmented choice (one of a few). Keyboard: Tab to it, arrows move, Space/Enter picks.
Row {
    id: seg
    property var options: []         // [{v, t}]
    property var value
    signal picked(var v)
    spacing: 0
    Repeater {
        model: seg.options
        AbstractButton {
            id: sb
            height: 32
            width: Math.max(56, lab.implicitWidth + 24)
            focusPolicy: Qt.StrongFocus
            hoverEnabled: true
            checked: seg.value === modelData.v
            onClicked: seg.picked(modelData.v)
            Accessible.name: modelData.t
            background: Rectangle {
                color: sb.checked ? Theme.accent : (sb.hovered ? Theme.raised : Theme.surface)
                border.width: 1; border.color: sb.checked ? Theme.accent : Theme.line
                Rectangle { anchors.fill: parent; anchors.margins: -3; color: "transparent"; border.width: 2; border.color: Theme.accent; visible: sb.visualFocus }
            }
            contentItem: Text {
                id: lab
                text: modelData.t
                horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                color: sb.checked ? Theme.onAccent : Theme.text
                font.family: Theme.fLabel; font.pixelSize: Theme.tBody - 1
            }
        }
    }
}
