import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."

Switch {
    id: interruptor

    Layout.fillWidth: true
    implicitHeight: 36
    leftPadding: 0
    rightPadding: 0
    font.family: Tema.fonte
    font.pixelSize: 15

    contentItem: Text {
        text: interruptor.text
        font: interruptor.font
        color: Tema.texto
        verticalAlignment: Text.AlignVCenter
        rightPadding: interruptor.indicator.width + 12
        elide: Text.ElideRight
    }

    indicator: Chanfro {
        x: interruptor.width - width
        y: (interruptor.height - height) / 2
        width: 48
        height: 24
        corte: 7
        cor: Tema.translucido(Tema.ciano, interruptor.checked ? 0.35 : 0.05)
        corBorda: Tema.translucido(Tema.ciano, interruptor.checked || interruptor.visualFocus ? 1 : 0.4)
        espessura: interruptor.visualFocus ? 2 : 1

        Behavior on cor {
            ColorAnimation { duration: Tema.media }
        }

        Chanfro {
            x: 4 + interruptor.visualPosition * (parent.width - width - 8)
            y: 4
            width: 18
            height: 16
            corte: 5
            cor: interruptor.checked ? Tema.ciano : Tema.textoFraco

            Behavior on x {
                NumberAnimation { duration: Tema.media; easing.type: Easing.OutCubic }
            }
            Behavior on cor {
                ColorAnimation { duration: Tema.media }
            }
        }
    }
}
