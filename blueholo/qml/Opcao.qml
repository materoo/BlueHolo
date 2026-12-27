import QtQuick
import "."

Botao {
    id: opcao

    property bool escolhida: false

    Accessible.checked: escolhida

    background: Chanfro {
        corte: 8
        cor: Tema.translucido(Tema.ciano, opcao.escolhida ? 0.32 : opcao.hovered ? 0.14 : 0.03)
        corBorda: Tema.translucido(Tema.ciano, opcao.escolhida || opcao.visualFocus ? 1 : 0.28)

        Behavior on cor {
            ColorAnimation { duration: Tema.media }
        }
        Behavior on corBorda {
            ColorAnimation { duration: Tema.media }
        }
    }
}
