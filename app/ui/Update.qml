import QtQuick

// Drops down from the menu bar / tray icon when a new version is out (app.py, update_found).
Item {
    id: root
    width: 340
    height: col.y + col.height + 16  // the window follows (ui.py)
    Theme { id: t }

    Rectangle {
        anchors.fill: parent
        radius: 18
        color: veil.glass ? "transparent" : t.bg  // the system glass is the background
        border.width: veil.glass ? 0 : 1; border.color: t.line
    }

    Text {  // close: don't ask again for this version
        id: close
        anchors { right: parent.right; top: parent.top; margins: 12 }
        text: "✕"; font.pixelSize: 13; color: closeMa.containsMouse ? t.fg : t.faint
        MouseArea { id: closeMa; anchors.fill: parent; anchors.margins: -8; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: veil.updateClose() }
        Accessible.role: Accessible.Button; Accessible.name: "Close"
    }

    Column {
        id: col
        x: 16; y: 16; width: parent.width - 32
        spacing: 14

        Row {
            spacing: 12
            Logo { size: 40; glow: false }
            Column {
                anchors.verticalCenter: parent.verticalCenter
                spacing: 2
                Text { text: "Veil " + veil.updateVersion + " is available"; font.family: t.font; font.pixelSize: 15; font.weight: Font.Medium; color: t.fg }
                Text { text: "You have " + veil.version + "."; font.family: t.font; font.pixelSize: 12; color: t.muted }
            }
        }

        Row {
            anchors.right: parent.right
            spacing: 8
            PillButton { small: true; kind: "ghost"; text: "Later"; onClicked: veil.updateLater() }
            PillButton { small: true; kind: "primary"; text: "Download now"; onClicked: veil.updateDownload() }
        }
    }
}
