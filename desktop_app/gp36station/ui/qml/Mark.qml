import QtQuick

// SIMULATED / REPLAY mark: a hatched tag (a pattern, not a colour), so it reads in grayscale and never looks like state.
Rectangle {
    id: m
    property string label: "SIMULATED"
    implicitWidth: t.implicitWidth + 20
    implicitHeight: 24
    color: Theme.text
    radius: Theme.radius
    clip: true
    Repeater {
        model: Math.ceil(m.width / 6) + 4
        Rectangle {
            width: 2; height: m.height * 1.6
            x: index * 6 - 8; y: -m.height * 0.3
            rotation: 35
            color: Theme.bg
            opacity: 0.22
        }
    }
    Text {
        id: t
        anchors.centerIn: parent
        text: m.label
        color: Theme.bg
        font.family: Theme.fLabel; font.pixelSize: 13; font.bold: true; font.letterSpacing: 1.2
    }
}
