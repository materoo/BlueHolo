import QtQuick
import QtQuick.Layouts
import "."

PainelFlutuante {
    id: painel

    required property var creditos

    titulo: qsTr("Sobre o BlueHolo")

    Rotulo {
        text: qsTr("Modelos 3D usados. O app aplica o efeito de holograma sobre eles.")
    }

    Repeater {
        model: painel.creditos

        Rotulo {
            required property var modelData

            color: Tema.texto
            text: qsTr("%1, de %2. %3").arg(modelData.titulo).arg(modelData.autor).arg(modelData.licenca)
                  + (modelData.link ? "\n" + modelData.link : "")
        }
    }

    Rotulo {
        color: Tema.texto
        text: qsTr("Fonte Chakra Petch, de Cadson Demak. SIL Open Font License 1.1") + "\nhttps://github.com/m4rc1e/Chakra-Petch"
    }

    Rotulo {
        text: "CC BY 3.0: https://creativecommons.org/licenses/by/3.0/\nCC0 1.0: https://creativecommons.org/publicdomain/zero/1.0/"
    }
}
