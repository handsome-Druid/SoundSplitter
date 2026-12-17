pragma ComponentBehavior: Bound
import QtMultimedia
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: root

    property string currentValue: ""
    required property string headerText
    required property MediaDevices mediaDevicesManager

    Layout.fillHeight: true
    Layout.fillWidth: true

    Label {
        font.pointSize: frame.font.pointSize * 1.25
        text: parent.headerText
    }

    Frame {
        id: frame

        Layout.fillHeight: true
        Layout.fillWidth: true

        ListView {
            id: listView

            anchors.fill: parent
            clip: true
            currentIndex: model.indexOf(root.currentValue)
            model: root.mediaDevicesManager.audioOutputs.map(device => device.description)

            delegate: ItemDelegate {
                required property string modelData

                highlighted: ListView.isCurrentItem
                text: modelData
                width: ListView.view.width

                onClicked: root.currentValue = modelData
            }
        }
    }
}
