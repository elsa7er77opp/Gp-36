import QtQuick

// What to do when there is nothing to show (no fake numbers).
Item {
    id: e
    property string title: ""
    property string body: ""
    property string icon: "link"
    Column {
        anchors.centerIn: parent
        width: Math.min(parent.width - 64, 520)
        spacing: 12
        Icon { name: e.icon; size: 32; color: Theme.text3 }
        Text { text: e.title; color: Theme.text; font.family: Theme.fLabel; font.pixelSize: Theme.tSection; width: parent.width; wrapMode: Text.WordWrap }
        Text { text: e.body; color: Theme.text2; font.family: Theme.fBody; font.pixelSize: Theme.tBody; width: parent.width; wrapMode: Text.WordWrap; lineHeight: 1.3 }
    }
}
