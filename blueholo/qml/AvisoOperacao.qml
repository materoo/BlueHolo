import QtQuick
import QtQuick.Layouts
import "."

Item {
    id: aviso

    required property var ponte
    readonly property bool aberto: ponte.mensagem !== ""
    property string texto: ""
    property bool sucesso: true
    property bool podeRepetir: false
    property real presenca: aberto ? 1 : 0

    function guardar() {
        if (!aberto)
            return
        texto = ponte.mensagem
        sucesso = ponte.sucesso
        podeRepetir = ponte.podeRepetir
    }

    implicitHeight: conteudo.implicitHeight + 28
    opacity: presenca
    visible: presenca > 0
    enabled: aberto
    Component.onCompleted: guardar()

    transform: Translate {
        y: (aviso.presenca - 1) * 18
    }

    Behavior on presenca {
        NumberAnimation { duration: Tema.media; easing.type: Easing.OutCubic }
    }

    Connections {
        target: aviso.ponte

        function onMudou() {
            aviso.guardar()
        }
    }

    Timer {
        interval: 5000
        running: aviso.aberto && aviso.sucesso
        onTriggered: aviso.ponte.dispensarMensagem()
    }

    Chanfro {
        anchors.fill: parent
        corte: 12
        cor: Tema.translucido(Tema.painel, 0.95)
        corBorda: Tema.translucido(aviso.sucesso ? Tema.ciano : Tema.vermelho, 0.7)
    }

    RowLayout {
        id: conteudo

        anchors.fill: parent
        anchors.margins: 14
        spacing: 10

        Text {
            Layout.fillWidth: true
            text: aviso.texto
            textFormat: Text.PlainText
            color: Tema.texto
            font.family: Tema.fonte
            font.pixelSize: 14
            wrapMode: Text.WordWrap
        }

        Botao {
            visible: aviso.podeRepetir
            text: qsTr("Tentar novamente")
            onClicked: aviso.ponte.repetir()
        }

        Botao {
            discreto: true
            text: qsTr("Fechar")
            onClicked: aviso.ponte.dispensarMensagem()
        }
    }
}
