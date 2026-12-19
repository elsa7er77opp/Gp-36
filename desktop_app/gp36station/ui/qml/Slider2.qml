import QtQuick
import QtQuick.Controls.Basic

// Themed slider: thin groove, accent fill, ring handle (visible in both themes, focus = thicker ring).
Slider {
    id: s
    background: Rectangle {
        x: s.leftPadding; y: s.topPadding + s.availableHeight / 2 - 2
        width: s.availableWidth; height: 4; radius: 2; color: Theme.line
        Rectangle { width: s.visualPosition * parent.width; height: parent.height; radius: 2; color: Theme.accent }
    }
    handle: Rectangle {
        x: s.leftPadding + s.visualPosition * (s.availableWidth - width)
        y: s.topPadding + s.availableHeight / 2 - height / 2
        width: 20; height: 20; radius: 10
        color: Theme.surface; border.width: s.activeFocus ? 3 : 2; border.color: Theme.accent
    }
}
