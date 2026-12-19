import QtQuick
import QtQuick.Controls.Basic

// Ctrl+K: type to filter, Enter runs, Esc closes. Every command also has its own key or button.
Popup {
    id: pal
    modal: true
    width: 560
    x: (parent.width - width) / 2; y: 96
    padding: 8
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
    background: Rectangle { color: Theme.raised; border.width: 1; border.color: Theme.lineStrong; radius: Theme.radius }

    property var all: [
        {n: "Go to Live", k: "Ctrl+1", f: function() { win.go(0) }},
        {n: "Go to Sensors", k: "Ctrl+2", f: function() { win.go(1) }},
        {n: "Go to Camera", k: "Ctrl+3", f: function() { win.go(2) }},
        {n: "Go to Guided tests", k: "Ctrl+4", f: function() { win.go(3) }},
        {n: "Go to Sessions", k: "Ctrl+5", f: function() { win.go(4) }},
        {n: "Go to Evidence", k: "Ctrl+6", f: function() { win.go(5) }},
        {n: "Go to System", k: "Ctrl+7", f: function() { win.go(6) }},
        {n: "STOP", k: "Space", f: function() { app.stop("palette") }},
        {n: "Resume (two steps)", k: "Ctrl+Shift+R", f: function() { win.askResume() }},
        {n: "Start / stop recording", k: "Ctrl+R", f: function() { app.toggleRecord("") }},
        {n: "Presentation mode", k: "F11", f: function() { win.togglePresent() }},
        {n: "Switch light / dark theme", k: "Ctrl+T", f: function() { win.toggleTheme() }},
        {n: "Detach picture to a new window", k: "", f: function() { win.detach("video") }},
        {n: "Detach plots to a new window", k: "", f: function() { win.detach("plots") }},
        {n: "Restart detection worker", k: "", f: function() { app.restartWorker() }},
        {n: "Save camera snapshot", k: "", f: function() { app.snapshot() }},
        {n: "Run self test", k: "", f: function() { win.go(6); pages.system.runSelfTest() }}
    ]
    property var shown: all

    function openPalette() { q.text = ""; filter(); open(); q.forceActiveFocus() }
    function filter() {
        var t = q.text.toLowerCase()
        shown = all.filter(function(c) { return c.n.toLowerCase().indexOf(t) >= 0 })
        list.currentIndex = 0
    }
    function run(i) { if (i >= 0 && i < shown.length) { var c = shown[i]; close(); c.f() } }

    contentItem: Column {
        spacing: 8
        TextField {
            id: q
            width: pal.width - 16
            placeholderText: "Type a command"
            font.family: Theme.fBody; font.pixelSize: 16
            color: Theme.text
            placeholderTextColor: Theme.text3
            background: Rectangle { color: Theme.surface; border.width: 1; border.color: q.activeFocus ? Theme.accent : Theme.line; radius: Theme.radius }
            onTextChanged: pal.filter()
            Keys.onDownPressed: list.currentIndex = Math.min(list.count - 1, list.currentIndex + 1)
            Keys.onUpPressed: list.currentIndex = Math.max(0, list.currentIndex - 1)
            Keys.onReturnPressed: pal.run(list.currentIndex)
            Keys.onEnterPressed: pal.run(list.currentIndex)
        }
        ListView {
            id: list
            width: pal.width - 16
            height: Math.min(contentHeight, 380)
            clip: true
            model: pal.shown
            delegate: Rectangle {
                width: list.width; height: 36
                color: ListView.isCurrentItem ? Theme.line : "transparent"
                radius: Theme.radius
                Text { anchors.left: parent.left; anchors.leftMargin: 12; anchors.verticalCenter: parent.verticalCenter; text: modelData.n; color: Theme.text; font.family: Theme.fBody; font.pixelSize: Theme.tBody }
                Text { anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; text: modelData.k; color: Theme.text3; font.family: Theme.fNum; font.pixelSize: Theme.tCaption }
                MouseArea { anchors.fill: parent; onClicked: pal.run(index) }
            }
        }
    }
}
