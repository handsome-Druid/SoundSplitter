import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

RowLayout {
    id: root

    enum Channel {
        Left,
        Right
    }

    required property int channel
    readonly property string muteKey: channel === VolumeSlider.Left ? "leftMute" : "rightMute"
    readonly property string volumeKey: channel === VolumeSlider.Left ? "leftVolume" : "rightVolume"
    required property var volumeManager

    spacing: 0

    ToolButton {
        id: volumeButton

        checkable: true
        checked: root.volumeManager[root.muteKey]
        display: AbstractButton.IconOnly
        height: slider.height
        icon.source: volumeButton.checked ? "qrc:/asset/volume-x.svg" : slider.value === 0 ? "qrc:/asset/volume.svg" : slider.value < 34 ? "qrc:/asset/volume-1.svg" : slider.value < 67 ? "qrc:/asset/volume-2.svg" : "qrc:/asset/volume-3.svg"
        width: height

        onToggled: root.volumeManager[root.muteKey] = checked
    }

    Slider {
        id: slider

        Layout.fillWidth: true
        from: 0
        stepSize: 1
        to: 100
        value: root.volumeManager[root.volumeKey]

        onMoved: {
            root.volumeManager[root.volumeKey] = value;
            if (root.volumeManager[root.muteKey])
                root.volumeManager[root.muteKey] = false;
        }
    }
}
