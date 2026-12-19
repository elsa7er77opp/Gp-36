import QtQuick
import QtQuick.Window
import GP36
import "."

// A panel in its own window, to move to a second screen.
Window {
    id: dw
    property string kind: "video"
    width: 960; height: 640
    color: Theme.bg
    title: "GP36 Station - " + (kind === "video" ? "picture" : "plots")
    Loader {
        anchors.fill: parent
        sourceComponent: dw.kind === "video" ? vid : plots
    }
    Component {
        id: vid
        Item {
            VideoItem {
                id: v
                anchors.fill: parent; anchors.margins: 16
                feed: "live"
                colors: ({"bg": "#000000", "text": "#E7E9EB", "text2": "#A3ACB4", "hazard": Theme.hazardBox, "coco": "#E7E9EB", "line": Theme.line})
                Component.onCompleted: app.attachLive(v)
            }
            Bezel { anchors.fill: parent; state: win.st }
        }
    }
    Component { id: plots; PlotDesk { snap: win.snap } }
    onClosing: destroy()
}
