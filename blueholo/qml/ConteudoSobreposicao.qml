import QtQuick
import "."

Item {
    id: conteudo

    property var dados: null
    readonly property bool semBateria: !dados || dados.bateria < 0

    Chanfro {
        anchors.fill: parent
        corte: 12
        cor: Tema.translucido(Tema.fundo, 0.72)
        corBorda: Tema.translucido(Tema.ciano, 0.35)
    }

    AnelBateria {
        id: anel

        x: 4
        y: 4
        width: 64
        height: 64
        espessura: 4
        bateria: conteudo.dados ? conteudo.dados.bateria : -1
        nivel: conteudo.dados ? conteudo.dados.nivel : "desconhecido"

        Image {
            anchors.centerIn: parent
            width: 44
            height: 44
            source: conteudo.dados ? conteudo.dados.miniatura : ""
            fillMode: Image.PreserveAspectFit
            mipmap: true
        }
    }

    Text {
        anchors.top: anel.bottom
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 4
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        text: !conteudo.dados ? "" : conteudo.semBateria ? qsTr("não\ndisponível") : conteudo.dados.textoBateria
        color: conteudo.dados ? Tema.corDoNivel(conteudo.dados.nivel) : Tema.textoFraco
        font.family: conteudo.semBateria ? Tema.fonte : Tema.fonteNumerica
        font.pixelSize: conteudo.semBateria ? 11 : 19
        lineHeight: 0.9
    }

    Scanlines {
        anchors.fill: parent
        anchors.margins: 4
        opacity: 0.35
    }
}
