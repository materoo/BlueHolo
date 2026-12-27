import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."

ApplicationWindow {
    id: janela

    required property var ponte
    required property var sobreposicoes
    required property var busca
    readonly property bool aVista: visible && visibility !== Window.Minimized
    readonly property bool podeBuscar: aVista && ponte.situacao === "ligado"
    property bool buscando: false
    property real passo: buscando ? 1 : 0

    width: 1080
    height: 760
    minimumWidth: 840
    minimumHeight: 540
    title: "BlueHolo"
    color: Tema.fundo
    onPodeBuscarChanged: if (!podeBuscar)
        buscando = false
    onBuscandoChanged: {
        paginaBusca.aberto = ""
        if (buscando)
            busca.iniciar()
        else
            busca.encerrar()
    }

    Behavior on passo {
        NumberAnimation { duration: 420; easing.type: Easing.InOutCubic }
    }

    Connections {
        target: janela.busca

        function onPareado() {
            janela.buscando = false
            paginaDispositivos.irAoInicio()
        }
    }

    Shortcut {
        sequence: "Escape"
        enabled: janela.buscando && !janela.ponte.ocupado
        onActivated: janela.buscando = false
    }

    RowLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 8

        Item {
            Layout.fillHeight: true
            Layout.preferredWidth: 340

            Chanfro {
                anchors.fill: parent
                corte: 22
                cor: Tema.translucido(Tema.painel, 0.85)
                corBorda: Tema.translucido(Tema.ciano, 0.28)
            }

            Item {
                id: trilho

                anchors.fill: parent
                anchors.margins: 18
                clip: true

                PaginaDispositivos {
                    id: paginaDispositivos

                    x: -40 * janela.passo
                    width: parent.width
                    height: parent.height
                    opacity: 1 - Math.min(1, janela.passo * 2)
                    visible: opacity > 0
                    enabled: !janela.buscando
                    ponte: janela.ponte
                    onProcurar: janela.buscando = true
                }

                PaginaBusca {
                    id: paginaBusca

                    x: 40 * (1 - janela.passo)
                    width: parent.width
                    height: parent.height
                    opacity: Math.max(0, janela.passo * 2 - 1)
                    visible: opacity > 0
                    enabled: janela.buscando
                    ponte: janela.ponte
                    busca: janela.busca
                    onVoltar: janela.buscando = false
                }
            }
        }

        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            PainelDestaque {
                anchors.fill: parent
                ponte: janela.ponte
                busca: janela.busca
                buscando: janela.buscando
                encontradoEscolhido: paginaBusca.aberto
                ativo: janela.aVista && !configuracoes.visible && !sobre.visible
            }

            Row {
                anchors.top: parent.top
                anchors.right: parent.right
                spacing: 4

                Botao {
                    discreto: true
                    text: qsTr("Configurações")
                    onClicked: configuracoes.open()
                }

                Botao {
                    discreto: true
                    text: qsTr("Sobre")
                    onClicked: sobre.open()
                }
            }

            AvisoOperacao {
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.leftMargin: 8
                anchors.topMargin: 48
                ponte: janela.ponte
            }
        }
    }

    Scanlines {
        anchors.fill: parent
        opacity: 0.3
    }

    PainelConfiguracoes {
        id: configuracoes

        ponte: janela.ponte
        sobreposicoes: janela.sobreposicoes
    }

    PainelSobre {
        id: sobre

        creditos: janela.ponte.creditos
    }

    PainelPareamento {
        busca: janela.busca
    }
}
