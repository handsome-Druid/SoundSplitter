from logging import getLogger
from typing import Literal, Self, override

from pycaw.callbacks import AudioEndpointVolumeCallback
from pycaw.constants import DEVICE_STATE, EDataFlow
from pycaw.utils import AudioDevice, AudioUtilities
from PySide6.QtCore import QMutex, QObject, QSettings, Qt, Signal, SignalInstance, Slot
from PySide6.QtMultimedia import QMediaDevices

_logger = getLogger(name=__name__)


class VolumeMonitor(QObject):
    finished = Signal()
    notify = Signal(object)

    class _VolumeCallback(AudioEndpointVolumeCallback):
        def __init__(self, parent: VolumeMonitor, /) -> None:
            super().__init__()
            self._parent: VolumeMonitor = parent

        @override
        def on_notify(
            self,
            new_volume: float,
            new_mute: int,
            event_context: object,
            channels: int,
            channel_volumes: list[float],
        ) -> None:
            self._parent.notify.emit(False if new_mute == 1 else new_volume)

    @Slot(object)
    def _on_notify(
        self,
        gain: float | Literal[False],
    ) -> None:
        try:
            applied: float = 0.0 if gain is False or gain is None else gain
            _logger.debug("VolumeMonitor gain updated: %.4f.", applied)
            self._volume.emit(applied)
        except BaseException:
            self.stop()
            raise

    def __init__(
        self,
        volume: SignalInstance,
        /,
        parent: QObject | None = None,
        *,
        objectName: str | None = None,
    ) -> None:
        super().__init__(parent, objectName=objectName)
        self._mutex = QMutex()
        self._volume: SignalInstance = volume
        try:
            self._device: AudioDevice = next(
                device_
                for device_ in AudioUtilities.GetAllDevices(
                    data_flow=EDataFlow.eRender.value,
                    device_state=DEVICE_STATE.ACTIVE.value,
                )
                if device_.id
                == bytes(
                    next(
                        device
                        for device in QMediaDevices.audioOutputs()
                        if device.description() == QSettings().value("volume")
                    )
                    .id()
                    .data()
                ).decode()
            )
        except StopIteration as e:
            raise RuntimeError(
                self.tr("Failed to find audio device for volume monitoring")
            ) from e
        self.notify.connect(self._on_notify, type=Qt.ConnectionType.QueuedConnection)

    @Slot()
    def start(
        self,
        /,
    ) -> None:
        try:
            if not self._mutex.try_lock():
                return
            try:
                self._callback = self._VolumeCallback(self)
                self._device.EndpointVolume.RegisterControlChangeNotify(self._callback)
            except BaseException:
                self._mutex.unlock()
                raise
            gain: float = (
                0.0
                if self._device.EndpointVolume.GetMute()
                else float(self._device.EndpointVolume.GetMasterVolumeLevelScalar())
            )
            _logger.info(
                self.tr("Volume monitor started (initial gain=%.4f)."), gain
            )
            self._volume.emit(gain)
        except BaseException:
            self.stop()
            raise

    def __enter__(self) -> Self:
        return self

    @Slot()
    def stop(
        self,
        /,
    ) -> None:
        is_running: bool = not self._mutex.try_lock()
        try:
            if is_running and hasattr(self, "_callback"):
                self._device.EndpointVolume.UnregisterControlChangeNotify(
                    self._callback
                )
        finally:
            self._mutex.unlock()
            if is_running:
                self.finished.emit()
