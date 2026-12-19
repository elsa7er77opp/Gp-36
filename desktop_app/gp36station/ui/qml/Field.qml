import QtQuick
import QtQuick.Controls.Basic

TextField {
    id: tf
    implicitHeight: 36
    color: Theme.text
    placeholderTextColor: Theme.text3
    selectionColor: Theme.accent
    selectedTextColor: Theme.onAccent
    font.family: Theme.fBody; font.pixelSize: Theme.tBody
    background: Rectangle { color: Theme.bg; radius: Theme.radius; border.width: tf.activeFocus ? 2 : 1; border.color: tf.activeFocus ? Theme.accent : Theme.line }
}
