import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."

PainelFlutuante {
    id: painel

    required property var busca
    property var pedido: null
    readonly property string tipo: pedido?.tipo ?? ""

    titulo: pedido ? qsTr("Parear %1").arg(pedido.nome) : ""
    fechavel: false
    closePolicy: Popup.NoAutoClose

    function atualizar() {
        const novo = busca.pedido
        if (novo) {
            pedido = novo
            if (!opened) {
                campo.clear()
                open()
            }
        } else {
            close()
        }
    }

    Component.onCompleted: Qt.callLater(atualizar)

    Connections {
        target: painel.busca

        function onMudou() {
            painel.atualizar()
        }
    }

    Rotulo {
        text: painel.tipo === "mostrar" ? qsTr("Digite este código no aparelho e aperte Enter nele.")
              : painel.tipo === "digitar" ? qsTr("Digite o código do aparelho. Em modelos antigos, costuma ser 0000 ou 1234.")
              : painel.pedido?.codigo ? qsTr("Confira se o mesmo código aparece no aparelho.")
              : qsTr("Este aparelho quer se parear com o computador.")
    }

    Text {
        Layout.fillWidth: true
        visible: !!painel.pedido?.codigo
        horizontalAlignment: Text.AlignHCenter
        text: painel.pedido?.codigo ?? ""
        textFormat: Text.PlainText
        color: Tema.ciano
        font.family: Tema.fonte
        font.pixelSize: 52
        font.weight: Font.Medium
        font.letterSpacing: 8
    }

    TextField {
        id: campo

        Layout.fillWidth: true
        implicitHeight: 48
        visible: painel.tipo === "digitar"
        focus: visible
        maximumLength: painel.pedido?.numerico ? 6 : 16
        horizontalAlignment: Text.AlignHCenter
        color: Tema.texto
        font.family: Tema.fonte
        font.pixelSize: 24
        Accessible.name: qsTr("Código do aparelho")
        onAccepted: painel.busca.enviarCodigo(text)
        background: Chanfro {
            cor: Tema.translucido(Tema.ciano, 0.05)
            corBorda: Tema.translucido(Tema.ciano, campo.activeFocus ? 1 : 0.4)
        }
    }

    Row {
        Layout.alignment: Qt.AlignRight
        spacing: 8

        Botao {
            text: qsTr("Cancelar")
            onClicked: painel.busca.cancelar()
        }

        Botao {
            visible: painel.tipo === "confirmar" || painel.tipo === "digitar"
            principal: true
            text: painel.tipo === "digitar" ? qsTr("Enviar código") : painel.pedido?.codigo ? qsTr("Os códigos são iguais") : qsTr("Parear")
            enabled: painel.tipo !== "digitar" || painel.busca.codigoValido(campo.text)
            onClicked: painel.tipo === "digitar" ? painel.busca.enviarCodigo(campo.text) : painel.busca.confirmar()
        }
    }
}
