import QtQuick
import "."

Window {
    id: ajuste

    required property var sobreposicoes
    readonly property var dados: sobreposicoes.emAjuste

    objectName: "ajuste"
    title: qsTr("Ajustar posição da sobreposição")
    flags: Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
    color: Qt.rgba(0, 0.03, 0.06, 0.55)
    visibility: Window.FullScreen
    onClosing: sobreposicoes.cancelarAjuste()
    Component.onCompleted: {
        icone.x = dados.x - Screen.virtualX
        icone.y = dados.y - Screen.virtualY
        requestActivate()
    }

    Shortcut {
        sequence: "Escape"
        onActivated: ajuste.sobreposicoes.cancelarAjuste()
    }

    ConteudoSobreposicao {
        id: icone

        width: ajuste.sobreposicoes.largura
        height: ajuste.sobreposicoes.altura
        dados: ajuste.dados
        opacity: ajuste.dados ? ajuste.dados.opacidade : 1

        MouseArea {
            property point inicio

            anchors.fill: parent
            cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
            onPressed: mouse => inicio = Qt.point(mouse.x, mouse.y)
            onPositionChanged: mouse => {
                const ponto = mapToItem(ajuste.contentItem, mouse.x, mouse.y)
                const encaixe = ajuste.sobreposicoes.encaixar(
                    ajuste,
                    Math.round(ponto.x - inicio.x + ajuste.x),
                    Math.round(ponto.y - inicio.y + ajuste.y))
                icone.x = encaixe[0] - ajuste.x
                icone.y = encaixe[1] - ajuste.y
            }
        }
    }

    Chanfro {
        x: icone.x - 4
        y: icone.y - 4
        width: icone.width + 8
        height: icone.height + 8
        corte: 14
        corBorda: Tema.ciano
        espessura: 2
    }

    Chanfro {
        anchors.centerIn: parent
        width: coluna.implicitWidth + 48
        height: coluna.implicitHeight + 40
        corte: 18
        cor: Tema.painel
        corBorda: Tema.translucido(Tema.ciano, 0.6)

        Column {
            id: coluna

            anchors.centerIn: parent
            spacing: 16

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: qsTr("Arraste o ícone até o lugar desejado")
                color: Tema.texto
                font.family: Tema.fonte
                font.pixelSize: 18
            }

            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: 10

                Botao {
                    principal: true
                    text: qsTr("Salvar")
                    onClicked: ajuste.sobreposicoes.salvarPosicao(
                        Math.round(icone.x + ajuste.x), Math.round(icone.y + ajuste.y))
                }

                Botao {
                    text: qsTr("Cancelar")
                    onClicked: ajuste.sobreposicoes.cancelarAjuste()
                }
            }
        }
    }
}
