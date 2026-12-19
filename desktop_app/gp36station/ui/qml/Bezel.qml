import QtQuick
import QtQuick.Shapes

// The signature: the frame around the road picture changes SHAPE with the state (works without colour).
//   SAFE    - open corner brackets (thin)
//   WARNING - closed frame, 6 px, hatched corner wedges
//   STOP    - heavy 14 px frame with cut corners (octagon outline)
Item {
    id: bz
    property string state: "STOP"
    readonly property color c: Theme.stateColor(state)
    readonly property real w: width
    readonly property real h: height

    // SAFE brackets
    Shape {
        anchors.fill: parent
        visible: bz.state === "SAFE"
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: bz.c; strokeWidth: 3; fillColor: "transparent"
            capStyle: ShapePath.FlatCap; joinStyle: ShapePath.MiterJoin
            PathSvg {
                property real bl: 28
                path: "M 1.5 " + bl + " L 1.5 1.5 L " + bl + " 1.5 "
                    + "M " + (bz.w - bl) + " 1.5 L " + (bz.w - 1.5) + " 1.5 L " + (bz.w - 1.5) + " " + bl + " "
                    + "M " + (bz.w - 1.5) + " " + (bz.h - bl) + " L " + (bz.w - 1.5) + " " + (bz.h - 1.5) + " L " + (bz.w - bl) + " " + (bz.h - 1.5) + " "
                    + "M " + bl + " " + (bz.h - 1.5) + " L 1.5 " + (bz.h - 1.5) + " L 1.5 " + (bz.h - bl)
            }
        }
    }
    // WARNING frame + corner wedges
    Rectangle {
        anchors.fill: parent
        visible: bz.state === "WARNING"
        color: "transparent"
        border.width: 6
        border.color: bz.c
    }
    Repeater {
        model: bz.state === "WARNING" ? 4 : 0
        Shape {
            width: 34; height: 34
            x: (index % 2) ? bz.w - width : 0
            y: index > 1 ? bz.h - height : 0
            rotation: [0, 90, 270, 180][index]
            preferredRendererType: Shape.CurveRenderer
            ShapePath { strokeColor: "transparent"; fillColor: bz.c
                PathSvg { path: "M 0 0 L 34 0 L 0 34 Z" } }
        }
    }
    // STOP octagon outline
    Shape {
        anchors.fill: parent
        visible: bz.state === "STOP"
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: bz.c; strokeWidth: 14; fillColor: "transparent"; joinStyle: ShapePath.MiterJoin
            PathSvg {
                property real k: 7
                property real cc: 36
                path: "M " + (k + cc) + " " + k + " L " + (bz.w - k - cc) + " " + k + " L " + (bz.w - k) + " " + (k + cc)
                    + " L " + (bz.w - k) + " " + (bz.h - k - cc) + " L " + (bz.w - k - cc) + " " + (bz.h - k)
                    + " L " + (k + cc) + " " + (bz.h - k) + " L " + k + " " + (bz.h - k - cc) + " L " + k + " " + (k + cc) + " Z"
            }
        }
    }
}
