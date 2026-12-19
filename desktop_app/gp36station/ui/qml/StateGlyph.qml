import QtQuick
import QtQuick.Shapes

// Shape of the state for small places (top bar, history strip legend): bracket / triangle / octagon.
Item {
    id: g
    property string state: "STOP"
    property color color: Theme.stateColor(state)
    property real size: 20
    implicitWidth: size; implicitHeight: size
    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        transform: Scale { xScale: g.width / 20; yScale: g.height / 20 }
        ShapePath {
            strokeColor: g.color
            strokeWidth: g.state === "SAFE" ? 2 : 0
            fillColor: g.state === "SAFE" ? "transparent" : g.color
            capStyle: ShapePath.FlatCap; joinStyle: ShapePath.MiterJoin
            PathSvg {
                path: g.state === "SAFE" ? "M 1 7 L 1 1 L 7 1 M 13 1 L 19 1 L 19 7 M 19 13 L 19 19 L 13 19 M 7 19 L 1 19 L 1 13"
                    : g.state === "WARNING" ? "M 10 1.5 L 19 18 L 1 18 Z"
                    : "M 6.5 1 L 13.5 1 L 19 6.5 L 19 13.5 L 13.5 19 L 6.5 19 L 1 13.5 L 1 6.5 Z"
            }
        }
    }
}
