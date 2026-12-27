import QtQuick
import QtQuick.Controls.Basic
import "."

Slider {
    id: deslizante

    implicitHeight: 28

    background: Rectangle {
        x: deslizante.leftPadding
        y: (deslizante.height - height) / 2
        width: deslizante.availableWidth
        height: 4
        radius: 2
        color: Tema.translucido(Tema.ciano, 0.2)

        Rectangle {
            width: deslizante.visualPosition * parent.width
            height: parent.height
            radius: 2
            color: Tema.ciano
        }
    }

    handle: Rectangle {
        x: deslizante.leftPadding + deslizante.visualPosition * (deslizante.availableWidth - width)
        y: (deslizante.height - height) / 2
        width: 18
        height: 18
        radius: 9
        color: Tema.painel
        border.color: Tema.ciano
        border.width: deslizante.visualFocus ? 3 : 2
    }
}
