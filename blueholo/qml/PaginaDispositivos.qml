import QtQuick
import QtQuick.Layouts
import "."

ColumnLayout {
    id: pagina

    required property var ponte
    property string aberto: ""
    property bool escolheu: false
    readonly property string destacado: ponte.destaque?.caminho ?? ""

    signal procurar()

    function irAoInicio() {
        lista.positionViewAtBeginning()
    }

    spacing: 14
    onDestacadoChanged: {
        if (destacado !== "" || !escolheu)
            aberto = destacado
        escolheu = false
    }

    Text {
        text: qsTr("Seus dispositivos")
        color: Tema.texto
        font.family: Tema.fonte
        font.pixelSize: 20
        font.weight: Font.Medium
    }

    ListaAnimada {
        id: lista

        objectName: "lista"
        Layout.fillWidth: true
        Layout.fillHeight: true
        model: pagina.ponte.lista

        delegate: CartaoDispositivo {
            width: ListView.view.width
            ponte: pagina.ponte
            aberto: pagina.aberto === dados.caminho
            onClicked: {
                pagina.escolheu = true
                pagina.aberto = aberto && !dados.conectado ? "" : dados.caminho
                pagina.ponte.destacar(dados.caminho)
            }
        }
    }

    Botao {
        objectName: "procurar"
        Layout.fillWidth: true
        implicitHeight: 42
        principal: true
        text: qsTr("Procurar dispositivos")
        enabled: pagina.ponte.situacao === "ligado" && !pagina.ponte.ocupado
        onClicked: pagina.procurar()
    }
}
