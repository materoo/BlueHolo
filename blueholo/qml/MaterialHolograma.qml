import QtQuick
import QtQuick3D
import "."

CustomMaterial {
    property vector3d cor: Tema.vetor(Tema.ciano)
    property real tempo: 0

    shadingMode: CustomMaterial.Unshaded
    sourceBlend: CustomMaterial.One
    destinationBlend: CustomMaterial.One
    cullMode: Material.NoCulling
    depthDrawMode: Material.NeverDepthDraw
}
