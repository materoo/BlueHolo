import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."

ItemDelegate {
    id: cartao

    required property var dados
    required property var ponte
    property bool aberto: false
    readonly property bool emDestaque: ponte.destaque?.caminho === dados.caminho
    readonly property bool podeTrocar: !dados.conectado && !!ponte.destaque
    readonly property bool bloqueado: ponte.ocupado || ponte.situacao !== "ligado"

    padding: 12
    hoverEnabled: true
    Accessible.name: qsTr("%1, %2, bateria %3").arg(dados.nome).arg(dados.status).arg(dados.textoBateria)

    background: Chanfro {
        corte: 12
        cor: Tema.translucido(Tema.ciano, cartao.aberto ? 0.13 : cartao.hovered ? 0.07 : 0.02)
        corBorda: Tema.translucido(Tema.ciano, cartao.emDestaque || cartao.visualFocus ? 0.85 : cartao.aberto ? 0.4 : 0.14)

        Behavior on cor {
            ColorAnimation { duration: Tema.media }
        }
        Behavior on corBorda {
            ColorAnimation { duration: Tema.media }
        }
    }

    contentItem: ColumnLayout {
        spacing: 0

        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            AnelBateria {
                Layout.preferredWidth: 48
                Layout.preferredHeight: 48
                espessura: 3
                bateria: cartao.dados.bateria
                nivel: cartao.dados.nivel

                Image {
                    anchors.centerIn: parent
                    width: 32
                    height: 32
                    source: cartao.dados.miniatura
                    fillMode: Image.PreserveAspectFit
                    mipmap: true
                    opacity: cartao.dados.conectado ? 1 : 0.45

                    Behavior on opacity {
                        NumberAnimation { duration: Tema.media }
                    }
                }

                SequentialAnimation on opacity {
                    running: cartao.dados.emOperacao
                    loops: Animation.Infinite
                    alwaysRunToEnd: true

                    NumberAnimation { to: 0.35; duration: 480; easing.type: Easing.InOutSine }
                    NumberAnimation { to: 1; duration: 480; easing.type: Easing.InOutSine }
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 1

                Text {
                    Layout.fillWidth: true
                    text: cartao.dados.nome
                    textFormat: Text.PlainText
                    color: Tema.texto
                    font.family: Tema.fonte
                    font.pixelSize: 16
                    font.weight: Font.Medium
                    elide: Text.ElideRight
                }

                Text {
                    Layout.fillWidth: true
                    text: cartao.dados.status
                    color: cartao.dados.falhou ? Tema.vermelho
                           : cartao.dados.conectado ? Tema.ciano : Tema.textoFraco
                    font.family: Tema.fonte
                    font.pixelSize: 13
                    elide: Text.ElideRight

                    Behavior on color {
                        ColorAnimation { duration: Tema.media }
                    }
                }
            }

            Text {
                text: cartao.dados.bateria < 0 ? qsTr("não\ndisponível") : cartao.dados.textoBateria
                horizontalAlignment: Text.AlignRight
                color: Tema.corDoNivel(cartao.dados.nivel)
                opacity: cartao.dados.conectado ? 1 : 0
                visible: opacity > 0
                font.family: Tema.fonte
                font.weight: Font.Medium
                font.pixelSize: cartao.dados.bateria < 0 ? 12 : 19

                Behavior on opacity {
                    NumberAnimation { duration: Tema.media }
                }
            }
        }

        Expansivel {
            Layout.fillWidth: true
            aberto: cartao.aberto
            espaco: 12

            RowLayout {
                width: parent.width
                spacing: 8

                Botao {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    text: cartao.dados.conectado ? qsTr("Desconectar") : qsTr("Conectar")
                    enabled: !cartao.bloqueado
                    onClicked: cartao.dados.conectado
                               ? cartao.ponte.desconectar(cartao.dados.caminho)
                               : cartao.ponte.conectar(cartao.dados.caminho)
                }

                Botao {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    visible: cartao.podeTrocar
                    text: qsTr("Trocar")
                    enabled: !cartao.bloqueado
                    onClicked: cartao.ponte.trocarPara(cartao.dados.caminho)
                    ToolTip.visible: hovered
                    ToolTip.delay: 400
                    ToolTip.text: cartao.podeTrocar
                                  ? qsTr("Desconecta %1 e conecta este").arg(cartao.ponte.destaque.nome) : ""
                }
            }
        }
    }
}
