from typing import override

from PySide6.QtCore import Property, QObject, Signal, Slot

from soundsplitter.core import VolumeController


class VolumeManager(QObject):
    _leftDevice = Signal()
    _rightDevice = Signal()
    _leftVolume = Signal()
    _rightVolume = Signal()
    _leftMute = Signal()
    _rightMute = Signal()

    @override
    def __init__(
        self, /, parent: QObject | None = None, *, objectName: str | None = None
    ):
        super().__init__(parent, objectName=objectName)
        self._left_controller = VolumeController(parent=self)
        self._right_controller = VolumeController(parent=self)
        self._left_controller.notify.connect(
            lambda: (self._leftVolume.emit(), self._leftMute.emit())
        )
        self._right_controller.notify.connect(
            lambda: (self._rightVolume.emit(), self._rightMute.emit())
        )

    @Property(str, notify=_leftDevice)
    def leftDevice(self):
        return self._left_controller.device

    @leftDevice.setter
    def leftDevice(self, value: str):
        self._left_controller.device = value
        self._leftDevice.emit()
        self._leftVolume.emit()
        self._leftMute.emit()

    @Property(str, notify=_rightDevice)
    def rightDevice(self):
        return self._right_controller.device

    @rightDevice.setter
    def rightDevice(self, value: str):
        self._right_controller.device = value
        self._rightDevice.emit()
        self._rightVolume.emit()
        self._rightMute.emit()

    @Property(float, notify=_leftVolume)
    def leftVolume(self):
        return self._left_controller.volume_percent

    @leftVolume.setter
    def leftVolume(self, value: float):
        self._left_controller.volume_percent = value
        self._leftVolume.emit()

    @Property(float, notify=_rightVolume)
    def rightVolume(self):
        return self._right_controller.volume_percent

    @rightVolume.setter
    def rightVolume(self, value: float):
        self._right_controller.volume_percent = value
        self._rightVolume.emit()

    @Property(bool, notify=_leftMute)
    def leftMute(self):
        return self._left_controller.mute

    @leftMute.setter
    def leftMute(self, value: bool):
        self._left_controller.mute = value
        self._leftMute.emit()

    @Property(bool, notify=_rightMute)
    def rightMute(self):
        return self._right_controller.mute

    @rightMute.setter
    def rightMute(self, value: bool):
        self._right_controller.mute = value
        self._rightMute.emit()

    @Slot()
    def stop(self, /) -> None:
        try:
            self._left_controller.stop()
        finally:
            self._right_controller.stop()
