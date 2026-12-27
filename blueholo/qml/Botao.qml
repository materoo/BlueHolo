import QtQuick
import QtQuick.Controls.Basic
import "."

Button {
    id: botao

    property color cor: Tema.ciano
    property bool principal: false
    property bool discreto: false

    implicitHeight: 36
    leftPadding: 16
    rightPadding: 16
    font.family: Tema.fonte
    font.pixelSize: 14
    font.weight: Font.Medium
    opacity: enabled ? 1 : 0.35
    hoverEnabled: true
    scale: down ? 0.97 : 1

    Behavior on opacity {
        NumberAnimation { duration: Tema.media }
    }
    Behavior on scale {
        NumberAnimation { duration: Tema.rapida; easing.type: Easing.OutCubic }
    }

    contentItem: Text {
        text: botao.text
        font: botao.font
        color: botao.principal ? Tema.fundo : botao.cor
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }

    background: Chanfro {
        corte: 8
        cor: botao.principal ? Tema.translucido(botao.cor, botao.hovered ? 1 : 0.86)
             : Tema.translucido(botao.cor, botao.down ? 0.3 : botao.hovered ? 0.2 : botao.discreto ? 0 : 0.08)
        corBorda: Tema.translucido(botao.cor, botao.visualFocus ? 1 : botao.discreto ? 0 : 0.45)
        espessura: botao.visualFocus ? 2 : 1

        Behavior on cor {
            ColorAnimation { duration: Tema.rapida }
        }
        Behavior on corBorda {
            ColorAnimation { duration: Tema.rapida }
        }
    }
}
