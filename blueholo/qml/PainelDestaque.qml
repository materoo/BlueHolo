import QtQuick
import QtQuick.Layouts
import "."

Item {
    id: painel
    objectName: "destaque"

    required property var ponte
    required property var busca
    property bool ativo: true
    property bool buscando: false
    property string encontradoEscolhido: ""
    readonly property var alvo: ponte.situacao === "ligado" && !buscando ? ponte.destaque : null
    property var exibido: null
    property real revelacao: 0
    readonly property var mensagens: ({
        "carregando": ["", ""],
        "parado": ["Serviço de Bluetooth parado", "O app volta sozinho quando o serviço for iniciado."],
        "sem_adaptador": ["Nenhum adaptador Bluetooth encontrado", "Conecte ou ative um adaptador."],
        "desligado": ["Bluetooth desligado", "Ligue para ver e conectar seus dispositivos."],
        "ligado": ponte.dispositivos.length > 0
                  ? ["Nenhum dispositivo conectado", "Escolha um na lista para conectar."]
                  : ["Nenhum dispositivo pareado", "Procure um aparelho por perto para começar."]
    })

    function chave(dispositivo) {
        return dispositivo ? dispositivo.caminho + dispositivo.modelo.caminho : ""
    }

    function atualizar() {
        if (chave(alvo) === chave(exibido)) {
            exibido = alvo
            if (apagar.running) {
                apagar.stop()
                acender.start()
            }
        } else if (revelacao === 0) {
            materializar()
        } else if (!apagar.running) {
            acender.stop()
            apagar.start()
        }
    }

    function materializar() {
        exibido = alvo
        if (exibido)
            acender.start()
    }

    onAlvoChanged: atualizar()
    Component.onCompleted: atualizar()

    NumberAnimation {
        id: apagar

        target: painel
        property: "revelacao"
        to: 0
        duration: 420
        easing.type: Easing.InCubic
        onFinished: painel.materializar()
    }

    NumberAnimation {
        id: acender

        target: painel
        property: "revelacao"
        to: 1
        duration: 1300
        easing.type: Easing.InOutCubic
    }

    Holograma {
        id: cena

        anchors.fill: parent
        anchors.topMargin: 40
        anchors.bottomMargin: 120
        ativo: painel.ativo
        aceso: painel.ponte.situacao === "ligado"
        modelo: painel.exibido ? painel.exibido.modelo : null
        revelacao: painel.revelacao
        bateria: painel.alvo && painel.exibido ? painel.exibido.bateria : -1
        corBateria: Tema.corDoNivel(painel.exibido ? painel.exibido.nivel : "desconhecido")
        encontrados: painel.busca.lista
        escolhido: painel.encontradoEscolhido
        varredura: painel.buscando ? 1 : 0

        Behavior on varredura {
            NumberAnimation { duration: 600; easing.type: Easing.InOutCubic }
        }
    }

    ColumnLayout {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 24
        anchors.bottomMargin: 28 - 14 * (1 - painel.revelacao)
        visible: !!painel.exibido
        opacity: painel.revelacao
        spacing: 0

        Text {
            readonly property bool semDado: !painel.exibido || painel.exibido.bateria < 0

            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            text: semDado ? "Bateria não disponível" : painel.exibido.textoBateria
            color: cena.corBateria
            font.family: Tema.fonte
            font.weight: Font.Medium
            font.pixelSize: semDado ? 22 : 56
        }

        Text {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            text: painel.exibido ? painel.exibido.nome : ""
            textFormat: Text.PlainText
            color: Tema.texto
            font.family: Tema.fonte
            font.pixelSize: 24
            elide: Text.ElideRight
        }
    }

    ColumnLayout {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 40
        width: parent.width - 64
        opacity: painel.buscando && painel.revelacao === 0 ? 1 : 0
        visible: opacity > 0
        spacing: 4

        Behavior on opacity {
            NumberAnimation { duration: 400 }
        }

        Text {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            text: painel.busca.erro !== "" ? painel.busca.erro
                  : painel.busca.quantidade === 1 ? "1 aparelho por perto"
                  : painel.busca.quantidade > 1 ? painel.busca.quantidade + " aparelhos por perto"
                  : painel.busca.ativa ? "Procurando por perto" : "Nenhum aparelho encontrado"
            color: painel.busca.erro !== "" ? Tema.vermelho : Tema.texto
            font.family: Tema.fonte
            font.pixelSize: 26
            wrapMode: Text.WordWrap
        }

        Text {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            text: "Quanto mais perto do centro, mais forte o sinal."
            color: Tema.textoFraco
            font.family: Tema.fonte
            font.pixelSize: 15
            wrapMode: Text.WordWrap
        }
    }

    ColumnLayout {
        readonly property bool aberta: !painel.alvo && !painel.buscando && !painel.exibido
                                       && painel.ponte.situacao !== "carregando"

        anchors.horizontalCenter: parent.horizontalCenter
        y: parent.height * 0.24
        width: parent.width - 64
        opacity: aberta ? 1 : 0
        visible: opacity > 0
        enabled: aberta
        spacing: 12

        Behavior on opacity {
            NumberAnimation { duration: 400 }
        }

        Text {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            text: painel.mensagens[painel.ponte.situacao][0]
            color: Tema.texto
            font.family: Tema.fonte
            font.pixelSize: 26
            wrapMode: Text.WordWrap
        }

        Text {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            text: painel.mensagens[painel.ponte.situacao][1]
            color: Tema.textoFraco
            font.family: Tema.fonte
            font.pixelSize: 15
            wrapMode: Text.WordWrap
        }

        Botao {
            Layout.alignment: Qt.AlignHCenter
            visible: painel.ponte.situacao === "desligado"
            enabled: !painel.ponte.ocupado
            principal: true
            text: painel.ponte.ocupado ? "Ligando…" : "Ligar Bluetooth"
            onClicked: painel.ponte.ligar()
        }

        Botao {
            Layout.alignment: Qt.AlignHCenter
            Layout.maximumWidth: parent.width
            visible: painel.ponte.situacao === "ligado" && !!painel.ponte.ultimo
            enabled: !painel.ponte.ocupado
            text: painel.ponte.ultimo ? "Conectar " + painel.ponte.ultimo.nome : ""
            onClicked: painel.ponte.conectar(painel.ponte.ultimo.caminho)
        }
    }
}
