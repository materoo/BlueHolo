import QtQuick
import QtQuick3D
import BlueHolo
import "."

View3D {
    id: cena

    property var modelo: null
    property int bateria: -1
    property color corBateria: Tema.ciano
    property bool aceso: true
    property bool ativo: true
    property real revelacao: 1
    property real varredura: 0
    property var encontrados: null
    property string escolhido: ""
    property real tempo: 0
    property real energia: aceso ? 1 : 0.18
    property real carga: Math.max(0, bateria) / 100
    property var quadro: ({"revelacao": 0, "energia": 0.18, "carga": 0, "varredura": 0, "cor": Tema.ciano})
    readonly property bool ehImagem: !!modelo && modelo.formato === "png"
    readonly property bool ehMalha: !!modelo && modelo.formato === "glb"

    function amostrar() {
        return {
            "revelacao": revelacao,
            "energia": energia,
            "carga": carga,
            "varredura": varredura,
            "cor": corBateria
        }
    }

    Component.onCompleted: quadro = amostrar()

    Behavior on energia {
        NumberAnimation { duration: 700; easing.type: Easing.InOutCubic }
    }
    Behavior on carga {
        NumberAnimation { duration: 1100; easing.type: Easing.OutCubic }
    }
    Behavior on corBateria {
        ColorAnimation { duration: 500 }
    }

    environment: SceneEnvironment {
        backgroundMode: SceneEnvironment.Transparent
        tonemapMode: SceneEnvironment.TonemapModeNone
        antialiasingMode: SceneEnvironment.MSAA
        antialiasingQuality: SceneEnvironment.Medium
    }

    Timer {
        interval: 33
        repeat: true
        running: cena.ativo && (cena.aceso || cena.quadro.energia !== cena.energia)
        onTriggered: {
            cena.tempo += 0.033
            cena.quadro = cena.amostrar()
        }
    }

    PerspectiveCamera {
        position: Qt.vector3d(0, 2.35, 6.6)
        eulerRotation.x: -13
        fieldOfView: 34
        clipNear: 0.1
        clipFar: 50
    }

    Node {
        y: 1.32 + 0.04 * Math.sin(cena.tempo * 1.3)
        eulerRotation.y: cena.ehImagem ? 32 * Math.sin(cena.tempo * 0.8) : cena.tempo * 24

        Node {
            visible: cena.ehMalha && cena.quadro.revelacao > 0
            eulerRotation: cena.ehMalha ? Qt.vector3d(cena.modelo.rotacao[0], cena.modelo.rotacao[1], cena.modelo.rotacao[2])
                                        : Qt.vector3d(0, 0, 0)

            Model {
                geometry: GeometriaHolograma {
                    arquivo: cena.ehMalha ? cena.modelo.caminho : ""
                }
                materials: MaterialHolograma {
                    property real revelacao: cena.quadro.revelacao

                    vertexShader: "shaders/holograma.vert"
                    fragmentShader: "shaders/holograma.frag"
                    tempo: cena.tempo
                }
            }

            Model {
                geometry: GeometriaHolograma {
                    arestas: true
                    arquivo: cena.ehMalha ? cena.modelo.caminho : ""
                }
                materials: MaterialHolograma {
                    property real revelacao: cena.quadro.revelacao

                    vertexShader: "shaders/arestas.vert"
                    fragmentShader: "shaders/arestas.frag"
                    tempo: cena.tempo
                }
            }
        }

        Model {
            visible: cena.ehImagem && cena.quadro.revelacao > 0
            source: "#Rectangle"
            scale: cena.ehImagem ? Qt.vector3d(0.02 * cena.modelo.largura, 0.02 * cena.modelo.altura, 1)
                                 : Qt.vector3d(1, 1, 1)
            materials: MaterialHolograma {
                property real revelacao: cena.quadro.revelacao
                property TextureInput textura: TextureInput {
                    texture: Texture {
                        source: cena.ehImagem ? cena.modelo.url : ""
                    }
                }

                vertexShader: "shaders/placa.vert"
                fragmentShader: "shaders/placa.frag"
                tempo: cena.tempo
            }
        }
    }

    Repeater3D {
        model: cena.encontrados

        delegate: Node {
            id: ponto

            required property var dados
            readonly property bool escolhido: dados.caminho === cena.escolhido
            property real raio: dados.raio * 1.8
            property real presenca: 0
            property real altura: escolhido ? 1.5 : 0.45
            property real raioNoQuadro: raio
            property real topoNoQuadro: 0
            property real tamanhoNoQuadro: 0

            x: raioNoQuadro * Math.sin(dados.angulo * Math.PI / 180)
            z: -raioNoQuadro * Math.cos(dados.angulo * Math.PI / 180)
            Component.onCompleted: presenca = 1

            Connections {
                target: cena

                function onTempoChanged() {
                    ponto.raioNoQuadro = ponto.raio
                    ponto.topoNoQuadro = ponto.altura * ponto.presenca
                    ponto.tamanhoNoQuadro = ponto.presenca
                }
            }

            Behavior on raio {
                NumberAnimation { duration: 900; easing.type: Easing.InOutCubic }
            }
            Behavior on presenca {
                NumberAnimation { duration: 700; easing.type: Easing.OutCubic }
            }
            Behavior on altura {
                NumberAnimation { duration: 450; easing.type: Easing.OutCubic }
            }

            Model {
                source: "#Cylinder"
                y: ponto.topoNoQuadro / 2
                scale: Qt.vector3d(0.0007, 0.01 * ponto.topoNoQuadro, 0.0007)
                materials: MaterialHolograma {
                    property real brilho: (ponto.escolhido ? 0.9 : 0.4) * cena.quadro.varredura

                    vertexShader: "shaders/arestas.vert"
                    fragmentShader: "shaders/ponto.frag"
                }
            }

            Model {
                source: "#Sphere"
                y: ponto.topoNoQuadro
                scale: {
                    const lado = (ponto.escolhido ? 0.0018 : 0.0011) * ponto.tamanhoNoQuadro
                    return Qt.vector3d(lado, lado, lado)
                }
                materials: MaterialHolograma {
                    property real brilho: cena.quadro.varredura

                    vertexShader: "shaders/arestas.vert"
                    fragmentShader: "shaders/ponto.frag"
                }
            }
        }
    }

    Model {
        source: "#Rectangle"
        eulerRotation.x: -90
        scale: Qt.vector3d(0.036, 0.036, 1)
        materials: MaterialHolograma {
            property real carga: cena.quadro.carga
            property vector3d corAnel: Tema.vetor(cena.quadro.cor)
            property real intensidade: cena.quadro.energia
            property real varredura: cena.quadro.varredura

            vertexShader: "shaders/plano.vert"
            fragmentShader: "shaders/base.frag"
            tempo: cena.tempo
        }
    }

    Model {
        source: "#Cylinder"
        visible: cena.quadro.energia > 0.2
        y: 1.1
        scale: Qt.vector3d(0.021, 0.022, 0.021)
        materials: MaterialHolograma {
            property real intensidade: (cena.quadro.energia - 0.18) / 0.82 * (1 - 0.75 * cena.quadro.varredura)
                                       * (1 + 1.6 * Math.sin(Math.PI * cena.quadro.revelacao))

            vertexShader: "shaders/feixe.vert"
            fragmentShader: "shaders/feixe.frag"
        }
    }
}
