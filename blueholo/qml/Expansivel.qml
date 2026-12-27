import QtQuick

Item {
    id: expansivel

    property bool aberto: false
    property real espaco: 0
    default property alias conteudo: interno.data
    property real abertura: aberto ? 1 : 0

    implicitHeight: (interno.childrenRect.height + espaco) * abertura
    visible: abertura > 0
    clip: abertura < 1

    Behavior on abertura {
        NumberAnimation { duration: 280; easing.type: Easing.OutCubic }
    }

    Item {
        id: interno

        y: expansivel.espaco
        width: expansivel.width
        height: childrenRect.height
        opacity: expansivel.abertura
        enabled: expansivel.aberto
    }
}
