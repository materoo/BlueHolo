import QtQuick
import QtQuick.Dialogs
import QtQuick.Layouts
import "."

PainelFlutuante {
    id: painel

    required property var ponte
    required property var sobreposicoes
    property string caminho: ""
    readonly property var dispositivo: ponte.dispositivos.find(d => d.caminho === caminho) ?? null
    readonly property var sobreposicao: sobreposicoes.todas.find(s => s.caminho === caminho) ?? null
    readonly property bool sobreposicaoLigada: !!sobreposicao && sobreposicao.ligada

    titulo: "Configurações"
    onAboutToShow: {
        const inicial = ponte.destaque ?? ponte.dispositivos[0]
        caminho = inicial ? inicial.caminho : ""
        ponte.dispensarErroDeModelo()
    }

    ColumnLayout {
        visible: !!painel.dispositivo
        Layout.fillWidth: true
        spacing: 12

        Rotulo {
            text: "Dispositivo"
        }

        Flow {
            Layout.fillWidth: true
            spacing: 8

            Repeater {
                model: painel.ponte.dispositivos.length

                Opcao {
                    required property int index
                    readonly property var item: painel.ponte.dispositivos[index] ?? null

                    text: item ? item.nome : ""
                    escolhida: !!item && item.caminho === painel.caminho
                    onClicked: {
                        painel.caminho = item.caminho
                        painel.ponte.dispensarErroDeModelo()
                    }
                }
            }
        }

        Rotulo {
            Layout.topMargin: 8
            text: "Tipo do modelo"
        }

        Flow {
            Layout.fillWidth: true
            spacing: 8

            Opcao {
                text: "Automático"
                escolhida: !!painel.dispositivo && painel.dispositivo.tipoManual === ""
                onClicked: painel.ponte.definirTipo(painel.caminho, "")
            }

            Repeater {
                model: painel.ponte.tipos

                Opcao {
                    required property var modelData

                    text: modelData.nome
                    escolhida: !!painel.dispositivo && painel.dispositivo.tipoManual === modelData.chave
                    onClicked: painel.ponte.definirTipo(painel.caminho, modelData.chave)
                }
            }
        }

        Rotulo {
            Layout.topMargin: 8
            text: "Modelo próprio"
        }

        Rotulo {
            color: Tema.texto
            text: painel.dispositivo && painel.dispositivo.modeloProprio
                  ? "Em uso: seu arquivo " + painel.dispositivo.modelo.formato.toUpperCase() + "."
                  : "Em uso: o modelo do tipo. Você pode usar um PNG, de preferência com fundo transparente, ou um GLB."
        }

        Rotulo {
            visible: text !== ""
            color: Tema.vermelho
            text: painel.ponte.erroDeModelo
        }

        Flow {
            Layout.fillWidth: true
            spacing: 8

            Botao {
                text: "Escolher PNG ou GLB"
                onClicked: seletor.open()
            }

            Botao {
                visible: !!painel.dispositivo && painel.dispositivo.modeloProprio
                text: "Voltar ao modelo do tipo"
                onClicked: painel.ponte.removerModelo(painel.caminho)
            }
        }

        Interruptor {
            Layout.topMargin: 8
            text: "Mostrar bateria sobre as janelas"
            checked: painel.sobreposicaoLigada
            onToggled: painel.sobreposicoes.ligar(painel.caminho, checked)
        }

        RowLayout {
            visible: painel.sobreposicaoLigada
            Layout.fillWidth: true
            spacing: 12

            Rotulo {
                Layout.fillWidth: false
                text: "Opacidade"
            }

            Deslizante {
                Layout.fillWidth: true
                Accessible.name: "Opacidade da sobreposição"
                from: painel.sobreposicoes.opacidadeMinima
                to: 1
                value: painel.sobreposicao ? painel.sobreposicao.opacidade : 1
                onMoved: painel.sobreposicoes.definirOpacidade(painel.caminho, value, !pressed)
                onPressedChanged: if (!pressed)
                    painel.sobreposicoes.definirOpacidade(painel.caminho, value, true)
            }

            Rotulo {
                Layout.fillWidth: false
                color: Tema.texto
                text: painel.sobreposicao ? Math.round(painel.sobreposicao.opacidade * 100) + "%" : ""
            }
        }

        Botao {
            visible: painel.sobreposicaoLigada
            text: "Ajustar posição"
            onClicked: painel.sobreposicoes.ajustar(painel.caminho)
        }

        Rotulo {
            visible: painel.sobreposicaoLigada && !!painel.dispositivo && !painel.dispositivo.conectado
            text: "A sobreposição aparece quando o dispositivo conectar."
        }
    }

    Rectangle {
        Layout.fillWidth: true
        Layout.topMargin: 8
        implicitHeight: 1
        color: Tema.translucido(Tema.ciano, 0.2)
    }

    Interruptor {
        text: "Iniciar com o sistema, direto na bandeja"
        checked: painel.ponte.iniciaComOSistema
        onToggled: painel.ponte.definirInicioComOSistema(checked)
    }

    Rotulo {
        visible: text !== ""
        color: Tema.vermelho
        text: painel.ponte.erroDeInicio
    }

    FileDialog {
        id: seletor

        title: "Escolher modelo"
        nameFilters: ["Modelos (*.png *.PNG *.glb *.GLB)"]
        onAccepted: painel.ponte.associarModelo(painel.caminho, selectedFile)
    }
}
