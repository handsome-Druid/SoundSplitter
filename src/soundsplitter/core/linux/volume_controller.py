from logging import getLogger
from math import ceil
from select import POLLIN, POLLOUT, poll
from typing import Protocol, override

from pulsectl import Pulse
from PySide6.QtCore import QObject, QSocketNotifier, QTimer, Signal, Slot

_logger = getLogger(name=__name__)


class VolumeController(QObject):
    class _Sink(Protocol):
        class _PulseVolumeInfo(Protocol):
            values: list[float]

        index: int
        name: str
        description: str
        volume: _PulseVolumeInfo
        mute: int

    notify = Signal(object)
    _device: str = ""
    _pulse: Pulse | None = None
    _sink: _Sink | None = None
    _volume_percent: float = 100.0
    _mute: bool = False

    @override
    def __init__(
        self, /, parent: QObject | None = None, *, objectName: str | None = None
    ) -> None:
        super().__init__(parent, objectName=objectName)
        self._notifiers: list[QSocketNotifier] = []

    @property
    def device(self) -> str:
        self._refresh()
        return self._device

    @device.setter
    def device(self, value: str) -> None:
        self.stop()
        if value == "":
            return
        self._device = value
        try:
            self._pulse = Pulse(client_name="SoundSplitter volume")
            self._pulse.set_poll_func(func=self._poll)
            self._pulse.event_callback_set(
                func=lambda event: QTimer.singleShot(0, self, self._refresh)
            )
            self._pulse.event_mask_set("sink")
            self._refresh()
        except BaseException:
            self.stop()
            raise

    @property
    def volume_percent(self) -> float:
        self._refresh()
        return self._volume_percent

    @volume_percent.setter
    def volume_percent(self, value: float) -> None:
        self._refresh()
        if self._pulse is None or self._sink is None:
            return
        volumes = self._sink.volume
        channels: list[float] = volumes.values
        maximum: float = max(channels, default=0.0)
        volumes.values = [
            channel / maximum * value / 100 if maximum else value / 100
            for channel in channels
        ]
        self._pulse.sink_volume_set(self._sink.index, volumes)
        self._refresh()

    @property
    def mute(self) -> bool:
        self._refresh()
        return self._mute

    @mute.setter
    def mute(self, value: bool) -> None:
        self._refresh()
        if self._pulse is None or self._sink is None:
            return
        self._pulse.sink_mute(self._sink.index, value)
        self._refresh()

    def _poll(self, fds, timeout):
        for notifier in self._notifiers:
            notifier.setEnabled(False)
            notifier.deleteLater()
        self._notifiers.clear()
        pending = poll()
        for fd in fds:
            pending.register(fd.fd, fd.events)
            for mask, kind in (
                (POLLIN, QSocketNotifier.Type.Read),
                (POLLOUT, QSocketNotifier.Type.Write),
            ):
                if fd.events & mask:
                    notifier = QSocketNotifier(fd.fd, kind, parent=self)
                    notifier.activated.connect(self._on_change)
                    self._notifiers.append(notifier)
        ready: dict[int, int] = dict(
            pending.poll(None if timeout < 0 else ceil(timeout * 1000))
        )
        for fd in fds:
            fd.revents = ready.get(fd.fd, 0)
        return len(ready)

    @Slot()
    def _on_change(self) -> None:
        try:
            if self._pulse is not None:
                self._pulse.event_listen(timeout=0.001)
        except BaseException:
            self.stop()
            raise

    @Slot()
    def _refresh(self) -> None:
        try:
            if self._pulse is None:
                return
            endpoint: VolumeController._Sink | None = next(
                (
                    item
                    for item in self._pulse.sink_list()
                    if item.description == self._device
                ),
                None,
            )
            previous = (
                self._sink and self._sink.name,
                self._volume_percent,
                self._mute,
            )
            if endpoint is None:
                if self._sink is not None:
                    _logger.warning(
                        self.tr("Volume control device %r is no longer active."),
                        self._device,
                    )
                else:
                    _logger.warning(
                        self.tr("Volume control device %r not found."),
                        self._device,
                    )
                self.stop()
            else:
                if self._sink is None:
                    _logger.info(
                        self.tr("Volume controller bound to device %r (sink=%r)."),
                        self._device,
                        endpoint.name,
                    )
                self._sink = endpoint
                self._volume_percent: float = (
                    max(endpoint.volume.values, default=0.0) * 100
                )
                self._mute = bool(endpoint.mute)
            if previous != (
                self._sink and self._sink.name,
                self._volume_percent,
                self._mute,
            ):
                self.notify.emit(False if self._mute else self._volume_percent / 100.0)
        except BaseException:
            self.stop()
            raise

    @Slot()
    def stop(
        self,
        /,
    ) -> None:
        pulse: Pulse | None = self._pulse
        self._pulse = None
        self._device = ""
        self._sink = None
        self._volume_percent = 100.0
        self._mute = False
        try:
            for notifier in self._notifiers:
                notifier.setEnabled(False)
                notifier.deleteLater()
            self._notifiers.clear()
        finally:
            if pulse is not None:
                pulse.close()
