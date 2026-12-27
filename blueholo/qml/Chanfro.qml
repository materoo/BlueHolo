import QtQuick
import QtQuick.Shapes
import "."

Item {
    id: chanfro

    property real corte: 10
    property color cor: "transparent"
    property color corBorda: "transparent"
    property real espessura: 1

    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer

        ShapePath {
            fillColor: chanfro.cor
            strokeColor: chanfro.corBorda
            strokeWidth: chanfro.espessura
            joinStyle: ShapePath.MiterJoin
            startX: chanfro.corte
            startY: 0.5

            PathLine { x: chanfro.width - 0.5; y: 0.5 }
            PathLine { x: chanfro.width - 0.5; y: chanfro.height - chanfro.corte }
            PathLine { x: chanfro.width - chanfro.corte; y: chanfro.height - 0.5 }
            PathLine { x: 0.5; y: chanfro.height - 0.5 }
            PathLine { x: 0.5; y: chanfro.corte }
            PathLine { x: chanfro.corte; y: 0.5 }
        }
    }
}
