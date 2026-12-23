from ctypes import COMError
from logging import getLogger
from typing import Protocol, override

from pycaw.callbacks import AudioEndpointVolumeCallback
from pycaw.constants import DEVICE_STATE, EDataFlow
from pycaw.pycaw import AudioUtilities
from PySide6.QtCore import QObject, Signal

_logger = getLogger(name=__name__)


class VolumeController(QObject):
    notify = Signal(object)

    class _VolumeCallback(AudioEndpointVolumeCallback):
        def __init__(self, parent: VolumeController, /) -> None:
            super().__init__()
            self._parent: VolumeController = parent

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

    _device: _Device | None = None
    _endpoint_volume: VolumeController._EndpointVolume | None = None

    class _Device(Protocol):
        id: str
        FriendlyName: str
        volume_percent: float = 100.0
        EndpointVolume: VolumeController._EndpointVolume

    class _EndpointVolume(Protocol):
        def UnregisterControlChangeNotify(
            self, callback: VolumeController._VolumeCallback, /
        ): ...
        def RegisterControlChangeNotify(
            self, callback: VolumeController._VolumeCallback, /
        ): ...
        def GetMute(self, /) -> int: ...
        def SetMute(self, mute: int, event_context: object, /): ...

    @property
    def device(self) -> str:
        if self._detect() and self._device is not None:
            return self._device.FriendlyName
        return ""

    @device.setter
    def device(self, value: str) -> None:
        if self._detect() and self._endpoint_volume is not None:
            try:
                self._endpoint_volume.UnregisterControlChangeNotify(self._callback)
            except COMError as e:
                _logger.warning(
                    self.tr("Failed to unregister volume callback: %s"), e
                )
            self._device = self._endpoint_volume = None
        if value == "":
            return
        self._device: VolumeController._Device | None = next(
            (
                device
                for device in AudioUtilities.GetAllDevices(
                    data_flow=EDataFlow.eRender.value,
                    device_state=DEVICE_STATE.ACTIVE.value,
                )
                if device.FriendlyName == value
            ),
            None,
        )
        if self._device is None:
            _logger.warning(self.tr("Volume control device %r not found."), value)
            return
        self._endpoint_volume: VolumeController._EndpointVolume = (
            self._device.EndpointVolume
        )
        self.notify.emit(
            False
            if self._endpoint_volume.GetMute() == 1
            else self._device.volume_percent / 100.0
        )
        self._callback = VolumeController._VolumeCallback(self)
        self._endpoint_volume.RegisterControlChangeNotify(self._callback)
        _logger.info(self.tr("Volume controller bound to device %r."), value)

    @property
    def volume_percent(self) -> float:
        if self._detect() and self._device is not None:
            return self._device.volume_percent
        return 100.0

    @volume_percent.setter
    def volume_percent(self, value: float) -> None:
        if self._detect() and self._device is not None:
            self._device.volume_percent = value

    @property
    def mute(self) -> bool:
        if self._detect() and self._endpoint_volume is not None:
            return self._endpoint_volume.GetMute() == 1
        return False

    @mute.setter
    def mute(self, value: bool) -> None:
        if self._detect() and self._endpoint_volume is not None:
            self._endpoint_volume.SetMute(value, None)

    def _detect(self) -> bool:
        if self._device is None:
            return False
        try:
            if (
                AudioUtilities.GetDeviceEnumerator()
                .GetDevice(self._device.id)
                .GetState()
                == DEVICE_STATE.ACTIVE.value
            ):
                return True
            else:
                _logger.warning(
                    self.tr("Volume control device %r is no longer active."),
                    self._device.FriendlyName,
                )
                if self._endpoint_volume is not None and hasattr(self, "_callback"):
                    try:
                        self._endpoint_volume.UnregisterControlChangeNotify(
                            self._callback
                        )
                    except COMError as e:
                        _logger.warning(
                            self.tr("Failed to unregister volume callback: %s"), e
                        )
                self._device = self._endpoint_volume = None
                return False
        except COMError as e:
            _logger.warning(
                self.tr("Lost volume control device %r due to COM error: %s"),
                self._device.FriendlyName,
                e,
            )
            if self._endpoint_volume is not None and hasattr(self, "_callback"):
                try:
                    self._endpoint_volume.UnregisterControlChangeNotify(self._callback)
                except COMError as unreg_error:
                    _logger.warning(
                        self.tr("Failed to unregister volume callback: %s"),
                        unreg_error,
                    )
            self._device = self._endpoint_volume = None
            return False

    def stop(
        self,
        /,
    ) -> None:
        if (
            self._detect()
            and self._endpoint_volume is not None
            and hasattr(self, "_callback")
        ):
            try:
                self._endpoint_volume.UnregisterControlChangeNotify(self._callback)
            except COMError as e:
                _logger.warning(
                    self.tr("Failed to unregister volume callback: %s"), e
                )
            self._device = self._endpoint_volume = None
