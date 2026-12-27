import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."

ItemDelegate {
    id: cartao

    required property var dados
    required property var ponte
    required property var busca
    property bool aberto: false

    padding: 12
    hoverEnabled: true
    Accessible.name: qsTr("%1, %2, sinal %3 de 4").arg(dados.nome).arg(dados.tipo).arg(dados.sinal)

    background: Chanfro {
        corte: 12
        cor: Tema.translucido(Tema.ciano, cartao.aberto ? 0.13 : cartao.hovered ? 0.07 : 0.02)
        corBorda: Tema.translucido(Tema.ciano, cartao.aberto || cartao.visualFocus ? 0.85 : 0.14)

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

            Image {
                Layout.preferredWidth: 36
                Layout.preferredHeight: 36
                source: cartao.dados.miniatura
                fillMode: Image.PreserveAspectFit
                mipmap: true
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
                    font.pixelSize: 15
                    font.weight: Font.Medium
                    elide: Text.ElideRight
                }

                Text {
                    Layout.fillWidth: true
                    text: cartao.dados.emOperacao ? qsTr("Pareando…") : cartao.dados.tipo
                    color: cartao.dados.emOperacao ? Tema.ciano : Tema.textoFraco
                    font.family: Tema.fonte
                    font.pixelSize: 13
                }
            }

            Row {
                spacing: 3

                Repeater {
                    model: 4

                    Rectangle {
                        required property int index

                        y: 18 - height
                        width: 4
                        height: 6 + index * 4
                        color: Tema.ciano
                        opacity: index < cartao.dados.sinal ? 1 : 0.18

                        Behavior on opacity {
                            NumberAnimation { duration: Tema.media }
                        }
                    }
                }
            }
        }

        Expansivel {
            Layout.fillWidth: true
            aberto: cartao.aberto
            espaco: 12

            Botao {
                width: parent.width
                text: cartao.dados.emOperacao ? qsTr("Cancelar") : qsTr("Parear e conectar")
                enabled: cartao.dados.emOperacao || !cartao.ponte.ocupado
                onClicked: cartao.dados.emOperacao
                           ? cartao.busca.cancelar()
                           : cartao.busca.parear(cartao.dados.caminho)
            }
        }
    }
}
