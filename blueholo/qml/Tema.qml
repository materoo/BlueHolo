pragma Singleton
import QtQuick

QtObject {
    readonly property color fundo: "#050b12"
    readonly property color painel: "#0a1622"
    readonly property color ciano: "#4fe3ff"
    readonly property color texto: "#d8f6ff"
    readonly property color textoFraco: "#86aebd"
    readonly property color ambar: "#ffb84d"
    readonly property color vermelho: "#ff5c5c"
    readonly property string fonte: "Chakra Petch"
    readonly property string fonteNumerica: "Chakra Petch"
    readonly property int rapida: 150
    readonly property int media: 280
    readonly property int lenta: 900

    function translucido(cor, opacidade) {
        return Qt.rgba(cor.r, cor.g, cor.b, opacidade)
    }

    function vetor(cor) {
        return Qt.vector3d(cor.r, cor.g, cor.b)
    }

    function corDoNivel(nivel) {
        if (nivel === "critico")
            return vermelho
        if (nivel === "baixo")
            return ambar
        if (nivel === "desconhecido")
            return textoFraco
        return ciano
    }
}
