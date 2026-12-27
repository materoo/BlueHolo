import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."

Popup {
    id: painel

    property string titulo: ""
    property bool fechavel: true
    default property alias conteudo: corpo.data

    parent: Overlay.overlay
    anchors.centerIn: parent
    width: Math.min(620, parent.width - 48)
    height: Math.min(corpo.implicitHeight + 112, parent.height - 48)
    modal: true
    focus: true
    padding: 24
    Overlay.modal: Rectangle {
        color: Qt.rgba(0, 0.02, 0.04, 0.7)

        Behavior on opacity {
            NumberAnimation { duration: Tema.media }
        }
    }

    enter: Transition {
        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Tema.media; easing.type: Easing.OutCubic }
        NumberAnimation { property: "scale"; from: 0.95; to: 1; duration: Tema.media; easing.type: Easing.OutCubic }
    }
    exit: Transition {
        NumberAnimation { property: "opacity"; to: 0; duration: 180; easing.type: Easing.InCubic }
        NumberAnimation { property: "scale"; to: 0.97; duration: 180; easing.type: Easing.InCubic }
    }

    Behavior on height {
        enabled: painel.opened

        NumberAnimation { duration: Tema.media; easing.type: Easing.OutCubic }
    }

    background: Chanfro {
        corte: 22
        cor: Tema.painel
        corBorda: Tema.translucido(Tema.ciano, 0.6)
    }

    contentItem: ColumnLayout {
        spacing: 18

        RowLayout {
            Layout.fillWidth: true

            Text {
                Layout.fillWidth: true
                text: painel.titulo
                textFormat: Text.PlainText
                color: Tema.texto
                font.family: Tema.fonte
                font.pixelSize: 22
                font.weight: Font.Medium
                elide: Text.ElideRight
            }

            Botao {
                visible: painel.fechavel
                text: qsTr("Fechar")
                onClicked: painel.close()
            }
        }

        ScrollView {
            id: rolagem

            Layout.fillWidth: true
            Layout.fillHeight: true
            contentWidth: availableWidth
            clip: true

            ColumnLayout {
                id: corpo

                width: rolagem.availableWidth
                spacing: 12
            }
        }
    }
}
