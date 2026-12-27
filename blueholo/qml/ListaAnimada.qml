import QtQuick
import QtQuick.Controls.Basic
import "."

ListView {
    clip: true
    spacing: 8
    boundsBehavior: Flickable.StopAtBounds

    ScrollBar.vertical: ScrollBar {
        id: barra

        contentItem: Rectangle {
            implicitWidth: 3
            color: Tema.ciano
            opacity: barra.active && barra.size < 1 ? 0.6 : 0

            Behavior on opacity {
                NumberAnimation { duration: Tema.media }
            }
        }
    }

    add: Transition {
        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 320; easing.type: Easing.OutCubic }
        NumberAnimation { property: "x"; from: -24; to: 0; duration: 320; easing.type: Easing.OutCubic }
    }
    remove: Transition {
        NumberAnimation { property: "opacity"; to: 0; duration: 200 }
        NumberAnimation { property: "x"; to: -24; duration: 200; easing.type: Easing.InCubic }
    }
    displaced: Transition {
        NumberAnimation { property: "y"; duration: 320; easing.type: Easing.OutCubic }
        NumberAnimation { properties: "opacity"; to: 1; duration: 200 }
        NumberAnimation { properties: "x"; to: 0; duration: 200 }
    }
    move: Transition {
        NumberAnimation { property: "y"; duration: 380; easing.type: Easing.InOutCubic }
        NumberAnimation { properties: "opacity"; to: 1; duration: 200 }
        NumberAnimation { properties: "x"; to: 0; duration: 200 }
    }
}
