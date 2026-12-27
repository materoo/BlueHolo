import QtQuick
import QtQml
import "."

Item {
    id: raiz

    required property var sobreposicoes

    Instantiator {
        model: raiz.sobreposicoes.todas.length

        delegate: Window {
            id: janela

            required property int index
            readonly property var dados: raiz.sobreposicoes.todas[index] ?? null
            readonly property bool aberta: !!dados && dados.aberta

            property real presenca: 0

            function atualizar() {
                if (aberta && !visible) {
                    raiz.sobreposicoes.preparar(janela)
                    visible = true
                }
                presenca = aberta ? 1 : 0
                if (!aberta && presenca === 0)
                    visible = false
            }

            objectName: "sobreposicao"
            title: "BlueHolo sobreposição"
            flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                   | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus
            color: "transparent"
            width: raiz.sobreposicoes.largura
            height: raiz.sobreposicoes.altura
            x: dados ? dados.x : 0
            y: dados ? dados.y : 0
            visible: false
            onAbertaChanged: atualizar()
            onPresencaChanged: if (presenca === 0 && !aberta)
                visible = false
            Component.onCompleted: atualizar()

            Behavior on presenca {
                NumberAnimation { duration: Tema.media; easing.type: Easing.InOutCubic }
            }

            ConteudoSobreposicao {
                anchors.fill: parent
                dados: janela.dados
                opacity: (janela.dados ? janela.dados.opacidade : 1) * janela.presenca
            }
        }
    }

    Instantiator {
        model: raiz.sobreposicoes.emAjuste ? 1 : 0

        delegate: AjustePosicao {
            sobreposicoes: raiz.sobreposicoes
        }
    }
}
