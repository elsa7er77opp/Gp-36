import QtQuick
import QtQuick.Shapes

// One icon family: 20 px grid, 1.5 px stroke, square caps, mitred joins, drawn in code (no image files).
Item {
    id: root
    property string name: "live"
    property color color: Theme.text
    property real size: 20
    property bool filled: false
    implicitWidth: size; implicitHeight: size

    readonly property var paths: ({
        "live":     "M 2.75 4.75 L 17.25 4.75 L 17.25 15.25 L 2.75 15.25 Z M 7.5 15.25 L 9.25 8.5 M 12.5 15.25 L 10.75 8.5",
        "sensors":  "M 2.75 13.5 L 6 9 L 9 12 L 13 5 L 17.25 10 M 2.75 17.25 L 17.25 17.25",
        "camera":   "M 2.75 6.75 L 6.75 6.75 L 8 4.75 L 12 4.75 L 13.25 6.75 L 17.25 6.75 L 17.25 16.25 L 2.75 16.25 Z M 13 11.5 A 3 3 0 1 1 7 11.5 A 3 3 0 1 1 13 11.5",
        "tests":    "M 2.75 7.75 L 17.25 7.75 L 17.25 13.25 L 2.75 13.25 Z M 5.75 7.75 L 5.75 10.25 M 8.75 7.75 L 8.75 11 M 11.75 7.75 L 11.75 10.25 M 14.75 7.75 L 14.75 11",
        "sessions": "M 2.75 3.75 L 17.25 3.75 L 17.25 12.25 L 2.75 12.25 Z M 2.75 16.25 L 17.25 16.25 M 7.75 14.25 L 7.75 18.25",
        "evidence": "M 8.75 5.75 L 17.25 5.75 M 8.75 10 L 17.25 10 M 8.75 14.25 L 17.25 14.25 M 2.75 5.5 L 4 6.75 L 6.25 4.25 M 2.75 9.75 L 4 11 L 6.25 8.5 M 2.75 14.25 L 6.25 14.25",
        "system":   "M 2.75 5.75 L 17.25 5.75 M 2.75 10 L 17.25 10 M 2.75 14.25 L 17.25 14.25 M 7 4 L 7 7.5 M 13 8.25 L 13 11.75 M 9.5 12.5 L 9.5 16",
        "record":   "M 15 10 A 5 5 0 1 1 5 10 A 5 5 0 1 1 15 10",
        "stop":     "M 7.25 2.75 L 12.75 2.75 L 17.25 7.25 L 17.25 12.75 L 12.75 17.25 L 7.25 17.25 L 2.75 12.75 L 2.75 7.25 Z",
        "resume":   "M 5.75 3.75 L 16 10 L 5.75 16.25 Z",
        "snapshot": "M 2.75 7 L 2.75 2.75 L 7 2.75 M 13 2.75 L 17.25 2.75 L 17.25 7 M 17.25 13 L 17.25 17.25 L 13 17.25 M 7 17.25 L 2.75 17.25 L 2.75 13 M 12.5 10 A 2.5 2.5 0 1 1 7.5 10 A 2.5 2.5 0 1 1 12.5 10",
        "export":   "M 10 12.25 L 10 2.75 M 6.25 6.5 L 10 2.75 L 13.75 6.5 M 3.75 10.75 L 3.75 17.25 L 16.25 17.25 L 16.25 10.75",
        "search":   "M 13.25 8.5 A 4.75 4.75 0 1 1 3.75 8.5 A 4.75 4.75 0 1 1 13.25 8.5 M 12 12 L 17.25 17.25",
        "pause":    "M 6.75 3.75 L 6.75 16.25 M 13.25 3.75 L 13.25 16.25",
        "play":     "M 5.75 3.75 L 16 10 L 5.75 16.25 Z",
        "detach":   "M 9 3.75 L 3.75 3.75 L 3.75 16.25 L 16.25 16.25 L 16.25 11 M 11.5 3.75 L 16.25 3.75 L 16.25 8.5 M 16.25 3.75 L 9.5 10.5",
        "min":      "M 4.75 10 L 15.25 10",
        "max":      "M 4.75 4.75 L 15.25 4.75 L 15.25 15.25 L 4.75 15.25 Z",
        "close":    "M 5 5 L 15 15 M 15 5 L 5 15",
        "fault":    "M 10 2.75 L 17.25 16.25 L 2.75 16.25 Z M 10 7.5 L 10 11.5 M 10 13 L 10 14.5",
        "link":     "M 8 12 L 12 8 M 9 5.5 L 11 3.5 A 3.5 3.5 0 0 1 16.5 9 L 14.5 11 M 11 14.5 L 9 16.5 A 3.5 3.5 0 0 1 3.5 11 L 5.5 9",
        "folder":   "M 2.75 4.75 L 8 4.75 L 9.5 6.75 L 17.25 6.75 L 17.25 15.75 L 2.75 15.75 Z",
        "theme":    "M 17 10 A 7 7 0 1 1 3 10 A 7 7 0 1 1 17 10 M 10 3 L 10 17",
        "present":  "M 2.75 3.75 L 17.25 3.75 L 17.25 13.25 L 2.75 13.25 Z M 10 13.25 L 10 16.25 M 6.25 16.25 L 13.75 16.25",
        "check":    "M 4 10.5 L 8 14.25 L 16 5.75",
        "dash":     "M 5 10 L 15 10"
    })

    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        transform: Scale { xScale: root.width / 20; yScale: root.height / 20 }
        ShapePath {
            strokeColor: root.color
            strokeWidth: 1.5
            fillColor: root.filled ? root.color : "transparent"
            capStyle: ShapePath.SquareCap
            joinStyle: ShapePath.MiterJoin
            PathSvg { path: root.paths[root.name] || root.paths["dash"] }
        }
    }
}
