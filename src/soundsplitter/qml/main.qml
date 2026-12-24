pragma ComponentBehavior: Bound
import Qt.labs.folderlistmodel
import Qt.labs.platform as Platform
import QtCore
import QtMultimedia
import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts

import "components"

ApplicationWindow {
    id: applicationWindow

    required property bool compiled
    required property var daemon
    readonly property int pageMargin: 12
    required property var splitter
    property bool started: false
    required property var startupManager
    required property var volumeManager

    signal closeErrorDialogs
    signal warning(string messageType, string description, string details)

    font.pointSize: 12
    height: 600
    title: Qt.application.name
    visible: !Qt.application.arguments.includes("--hide")
    width: 800

    Component.onCompleted: Qt.callLater(() => !visible && settings.source && settings.left && settings.right && startButton.click())
    onClosing: close => {
        close.accepted = false;
        closeDialog.open();
    }
    onWarning: function (messageType: string, description: string, details: string): void {
        if (visible) {
            (errorDialog.createObject(applicationWindow, {
                    text: messageType,
                    informativeText: description,
                    detailedText: details
                }) as MessageDialog).open();
        }
    }

    Connections {
        function onRequestShow(): void {
            showWindow.triggered();
        }

        target: applicationWindow.daemon
    }

    Connections {
        function onFinished(): void {
            startButton.enabled = true;
        }

        target: applicationWindow.splitter
    }

    Connections {
        function onAboutToQuit(): void {
            stopButton.enabled && stopButton.click();
            applicationWindow.volumeManager.stop();
        }

        target: Qt.application
    }

    Component {
        id: errorDialog

        MessageDialog {
            buttons: MessageDialog.Ok
            modality: Qt.ApplicationModal
            title: applicationWindow.title

            Component.onCompleted: applicationWindow.closeErrorDialogs.connect(reject)
            onAccepted: destroy()
            onRejected: destroy()
        }
    }

    Settings {
        id: settings

        property alias language: languageComboBox.currentValue
        property alias left: leftListView.currentValue
        property alias left_latency_ms: leftLatencySpinBox.value
        property alias loopback: loopbackBox.checked
        property alias right: rightListView.currentValue
        property alias right_latency_ms: rightLatencySpinBox.value
        property alias source: sourceComboBox.currentValue
        property alias volume: volumeComboBox.currentValue
    }

    Binding {
        property: "leftDevice"
        target: applicationWindow.volumeManager
        value: settings.left
    }

    Binding {
        property: "rightDevice"
        target: applicationWindow.volumeManager
        value: settings.right
    }

    ComboBox {
        id: languageComboBox

        implicitContentWidthPolicy: ComboBox.WidestText
        model: ["en_US", ...Array.from({
                length: i18n.count
            }, (_, i) => i18n.get(i, "fileBaseName").replace(/^qml_/, ""))]

        onActivated: {
            Qt.uiLanguage = currentText === "en_US" ? "" : currentText;
            console.info(qsTr("Language changed to %1.").arg(currentText));
        }

        anchors {
            margins: applicationWindow.pageMargin
            right: parent.right
            top: parent.top
        }

        FolderListModel {
            id: i18n

            folder: Qt.resolvedUrl("i18n")
            nameFilters: ["qml_*.qm"]
            showDirs: false
        }
    }

    Label {
        id: languageLabel

        text: qsTr("Language:")

        anchors {
            right: languageComboBox.left
            verticalCenter: languageComboBox.verticalCenter
        }
    }

    FontLoader {
        id: comicFont

        source: "assets/ComicNeue-Bold.ttf"
    }

    Row {
        id: header

        height: implicitHeight * scale
        scale: Math.min(width / implicitWidth, applicationWindow.height / 8 / implicitHeight)
        transformOrigin: Item.TopLeft

        anchors {
            left: parent.left
            margins: applicationWindow.pageMargin
            right: parent.right
            top: parent.top
        }

        Image {
            fillMode: Image.PreserveAspectFit
            height: titleLabel.implicitHeight
            source: "assets/icon.svg"
            width: height
        }

        Label {
            id: titleLabel

            font.bold: true
            font.family: comicFont.name
            text: applicationWindow.title
        }
    }

    RowLayout {
        id: boxesLayout

        anchors {
            margins: applicationWindow.pageMargin
            right: parent.right
            top: languageComboBox.bottom
        }

        CheckBox {
            id: startupBox

            checked: applicationWindow.startupManager.enabled
            text: qsTr("Launch on startup")
            visible: applicationWindow.compiled

            onToggled: applicationWindow.startupManager.enabled = checked
        }

        CheckBox {
            id: loopbackBox

            enabled: Qt.platform.os == "windows" && startButton.enabled
            text: qsTr("Loopback")

            onToggled: settings.source = ""
        }
    }

    MediaDevices {
        id: mediaDevices

        function onAudioDeviceChanged(): void {
            if (applicationWindow.started && startButton.enabled && settings.source && settings.left && settings.right) {
                applicationWindow.closeErrorDialogs();
                startButton.click();
            }
        }

        onAudioInputsChanged: Qt.callLater(onAudioDeviceChanged)
        onAudioOutputsChanged: Qt.callLater(onAudioDeviceChanged)
    }

    ComboBox {
        id: sourceComboBox

        enabled: Qt.platform.os == "windows" && startButton.enabled
        implicitContentWidthPolicy: ComboBox.WidestText
        model: (loopbackBox.checked ? mediaDevices.audioOutputs : mediaDevices.audioInputs).map(device => device.description)

        anchors {
            margins: applicationWindow.pageMargin
            right: parent.right
            top: boxesLayout.bottom
        }
    }

    Label {
        id: sourceLabel

        color: sourceComboBox.currentIndex >= 0 ? "green" : "red"
        enabled: sourceComboBox.enabled
        text: sourceComboBox.currentIndex >= 0 ? qsTr("Audio input source selected:") : qsTr("No Audio input source selected:")

        anchors {
            right: sourceComboBox.left
            rightMargin: applicationWindow.pageMargin / 2
            verticalCenter: sourceComboBox.verticalCenter
        }
    }

    ComboBox {
        id: volumeComboBox

        enabled: volumeCheckBox.checked && startButton.enabled
        implicitContentWidthPolicy: ComboBox.WidestText
        model: mediaDevices.audioOutputs.map(device => device.description)

        anchors {
            margins: applicationWindow.pageMargin
            right: parent.right
            top: sourceComboBox.bottom
        }
    }

    CheckBox {
        id: volumeCheckBox

        enabled: startButton.enabled
        text: qsTr("Volume monitor")

        Component.onCompleted: settings.volume && (checked = true)
        onToggled: settings.volume = checked && Qt.platform.os === "linux" ? settings.source : ""

        anchors {
            right: volumeComboBox.left
            rightMargin: applicationWindow.pageMargin / 2
            verticalCenter: volumeComboBox.verticalCenter
        }
    }

    LatencySpinBox {
        id: rightLatencySpinBox

        enabled: startButton.enabled
        value: 0

        anchors {
            margins: applicationWindow.pageMargin
            right: parent.right
            top: volumeComboBox.bottom
        }
    }

    Label {
        id: rightLatencyLabel

        enabled: rightLatencySpinBox.enabled
        text: qsTr("Right channel latency(ms):")

        anchors {
            right: rightLatencySpinBox.left
            rightMargin: applicationWindow.pageMargin / 2
            verticalCenter: rightLatencySpinBox.verticalCenter
        }
    }

    LatencySpinBox {
        id: leftLatencySpinBox

        enabled: startButton.enabled
        value: 0

        anchors {
            right: rightLatencyLabel.left
            rightMargin: applicationWindow.pageMargin
            verticalCenter: rightLatencyLabel.verticalCenter
        }
    }

    Label {
        id: leftLatencyLabel

        enabled: leftLatencySpinBox.enabled
        text: qsTr("Left channel latency(ms):")

        anchors {
            right: leftLatencySpinBox.left
            rightMargin: applicationWindow.pageMargin / 2
            verticalCenter: leftLatencySpinBox.verticalCenter
        }
    }

    RowLayout {
        id: buttonsLayout

        height: applicationWindow.height / 16
        uniformCellSizes: true

        anchors {
            bottom: parent.bottom
            horizontalCenter: listsLayout.horizontalCenter
            margins: applicationWindow.pageMargin
        }

        Button {
            id: startButton

            Layout.fillHeight: true
            font.pixelSize: parent.height * 0.5
            text: qsTr("Start Splitting")

            onClicked: {
                startButton.enabled = false;
                applicationWindow.started = true;
                applicationWindow.splitter.start();
            }
        }

        Button {
            id: stopButton

            Layout.fillHeight: true
            enabled: !startButton.enabled
            font.pixelSize: parent.height * 0.5
            text: qsTr("Stop Splitting")

            onClicked: {
                applicationWindow.started = false;
                applicationWindow.splitter.stop();
            }
        }
    }

    RowLayout {
        id: slidersLayout

        uniformCellSizes: true

        anchors {
            bottom: buttonsLayout.top
            left: parent.left
            margins: applicationWindow.pageMargin
            right: parent.right
        }

        VolumeSlider {
            channel: VolumeSlider.Left
            volumeManager: applicationWindow.volumeManager
        }

        VolumeSlider {
            channel: VolumeSlider.Right
            volumeManager: applicationWindow.volumeManager
        }
    }

    RowLayout {
        id: listsLayout

        uniformCellSizes: true

        anchors {
            bottom: slidersLayout.top
            left: parent.left
            margins: applicationWindow.pageMargin
            right: parent.right
            top: leftLatencySpinBox.bottom
        }

        AudioOutputsListView {
            id: leftListView

            enabled: startButton.enabled
            headerText: qsTr("Select left channel device:")
            mediaDevicesManager: mediaDevices
        }

        AudioOutputsListView {
            id: rightListView

            enabled: startButton.enabled
            headerText: qsTr("Select right channel device:")
            mediaDevicesManager: mediaDevices
        }
    }

    Dialog {
        id: closeDialog

        anchors.centerIn: parent
        modal: true
        standardButtons: Dialog.Yes | Dialog.No
        title: applicationWindow.title

        contentItem: ColumnLayout {
            Label {
                text: qsTr("Are you sure you want to quit?")
            }

            CheckBox {
                id: hideCheckBox

                checked: true
                text: qsTr("Hide to tray instead of exiting")
            }
        }

        onClosed: result === Dialog.Accepted && (hideCheckBox.checked ? trayIcon.available ? applicationWindow.hide() : applicationWindow.showMinimized() : Qt.exit(0))
    }

    Platform.SystemTrayIcon {
        id: trayIcon

        icon.source: Qt.resolvedUrl("assets/icon.svg")
        tooltip: applicationWindow.title
        visible: true

        menu: Platform.Menu {
            Platform.MenuItem {
                id: showWindow

                text: qsTr("Show main window")

                onTriggered: {
                    applicationWindow.visibility === Window.Minimized ? applicationWindow.showNormal() : applicationWindow.visible || applicationWindow.show();
                    applicationWindow.raise();
                    applicationWindow.requestActivate();
                }
            }

            Platform.MenuItem {
                text: qsTr("Hide to tray")

                onTriggered: trayIcon.available ? applicationWindow.hide() : applicationWindow.showMinimized()
            }

            Platform.MenuSeparator {
            }

            Platform.MenuItem {
                enabled: startButton.enabled
                text: startButton.text

                onTriggered: startButton.click()
            }

            Platform.MenuItem {
                enabled: stopButton.enabled
                text: stopButton.text

                onTriggered: stopButton.click()
            }

            Platform.MenuSeparator {
            }

            Platform.MenuItem {
                text: qsTr("Quit %1").arg(applicationWindow.title)

                onTriggered: Qt.exit(0)
            }
        }

        onActivated: reason => reason != Platform.SystemTrayIcon.Context && showWindow.triggered()
    }
}
