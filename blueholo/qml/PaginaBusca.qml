import QtQuick
import QtQuick.Layouts
import "."

ColumnLayout {
    id: pagina

    required property var ponte
    required property var busca
    property string aberto: ""

    signal voltar()

    spacing: 14

    RowLayout {
        Layout.fillWidth: true

        Text {
            Layout.fillWidth: true
            text: "Por perto"
            color: Tema.texto
            font.family: Tema.fonte
            font.pixelSize: 20
            font.weight: Font.Medium
        }

        Botao {
            text: "Voltar"
            enabled: !pagina.ponte.ocupado
            onClicked: pagina.voltar()
        }
    }

    Rotulo {
        text: "Ative o modo de pareamento no aparelho. Em fones, costuma ser segurar o botão do estojo."
    }

    ListaAnimada {
        objectName: "encontrados"
        Layout.fillWidth: true
        Layout.fillHeight: true
        model: pagina.busca.lista

        delegate: CartaoEncontrado {
            width: ListView.view.width
            ponte: pagina.ponte
            busca: pagina.busca
            aberto: pagina.aberto === dados.caminho
            onClicked: pagina.aberto = aberto && !dados.emOperacao ? "" : dados.caminho
        }
    }

    Interruptor {
        visible: pagina.busca.semNome > 0
        font.pixelSize: 14
        text: "Mostrar " + pagina.busca.semNome + " sem nome"
        checked: pagina.busca.mostrarSemNome
        onToggled: pagina.busca.mostrarSemNome = checked
    }

    Botao {
        Layout.fillWidth: true
        implicitHeight: 42
        text: pagina.busca.ativa ? "Procurando…" : "Procurar de novo"
        enabled: !pagina.busca.ativa && !pagina.ponte.ocupado
        onClicked: pagina.busca.iniciar()
    }
}
