import QtQuick
import QtQuick.Shapes
import "."

Item {
    id: anel

    property int bateria: -1
    property string nivel: "desconhecido"
    property real espessura: 10
    property color cor: Tema.corDoNivel(nivel)
    property real carga: Math.max(0, bateria)

    Behavior on carga {
        NumberAnimation { duration: Tema.lenta; easing.type: Easing.OutCubic }
    }
    Behavior on cor {
        ColorAnimation { duration: Tema.media }
    }

    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer

        ShapePath {
            strokeColor: Tema.translucido(anel.cor, 0.18)
            strokeWidth: anel.espessura
            fillColor: "transparent"
            capStyle: ShapePath.FlatCap

            PathAngleArc {
                centerX: anel.width / 2
                centerY: anel.height / 2
                radiusX: (anel.width - anel.espessura) / 2
                radiusY: (anel.height - anel.espessura) / 2
                startAngle: 0
                sweepAngle: 360
            }
        }

        ShapePath {
            strokeColor: anel.carga > 0.5 ? anel.cor : "transparent"
            strokeWidth: anel.espessura
            fillColor: "transparent"
            capStyle: ShapePath.FlatCap

            PathAngleArc {
                centerX: anel.width / 2
                centerY: anel.height / 2
                radiusX: (anel.width - anel.espessura) / 2
                radiusY: (anel.height - anel.espessura) / 2
                startAngle: -90
                sweepAngle: 3.6 * anel.carga
            }
        }
    }
}
