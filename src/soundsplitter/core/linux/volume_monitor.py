from logging import getLogger
from math import ceil
from select import POLLIN, POLLOUT, poll
from typing import Literal, Self

from pulsectl import Pulse
from PySide6.QtCore import (
    QMutex,
    QObject,
    QSettings,
    QSocketNotifier,
    Qt,
    QTimer,
    Signal,
    SignalInstance,
    Slot,
)
from PySide6.QtMultimedia import QAudioDevice, QMediaDevices

_logger = getLogger(name=__name__)


class VolumeMonitor(QObject):
    finished = Signal()
    notify = Signal(object)
    _pulse: Pulse | None = None
    _state: tuple[bool, float] | None = None

    @Slot(object)
    def _on_notify(
        self,
        gain: float | Literal[False],
    ) -> None:
        try:
            if self._pulse is None:
                return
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
        self._notifiers: list[QSocketNotifier] = []
        try:
            device: QAudioDevice = next(
                device
                for device in QMediaDevices.audioOutputs()
                if device.description() == QSettings().value("volume")
            )
        except StopIteration as e:
            raise RuntimeError(
                self.tr("Failed to find audio device for volume monitoring")
            ) from e
        self._device_name: str = bytes(device.id().data()).decode()
        self._description: str = device.description()
        self.notify.connect(self._on_notify, type=Qt.ConnectionType.QueuedConnection)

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
                    notifier = QSocketNotifier(fd.fd, kind, self)
                    notifier.activated.connect(self._on_change)
                    self._notifiers.append(notifier)
        ready = dict(pending.poll(None if timeout < 0 else ceil(timeout * 1000)))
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
        if self._pulse is None:
            return
        try:
            sink = next(
                (item for item in self._pulse.sink_list() if item.index == self._index),
                None,
            )
            if sink is None:
                raise RuntimeError(
                    self.tr("Failed to find audio device for volume monitoring")
                )
            mute = bool(sink.mute)
            volume = float(max(sink.volume.values, default=0.0))
            state = (mute, volume)
            if state != self._state:
                self._state = state
                self.notify.emit(False if mute else volume)
        except BaseException:
            self.stop()
            raise

    def _cleanup(self) -> None:
        pulse = self._pulse
        self._pulse = None
        self._state = None
        try:
            for notifier in self._notifiers:
                notifier.setEnabled(False)
                notifier.deleteLater()
            self._notifiers.clear()
        finally:
            if pulse is not None:
                pulse.close()

    @Slot()
    def start(
        self,
        /,
    ) -> None:
        try:
            if not self._mutex.try_lock():
                return
            try:
                self._pulse = Pulse("SoundSplitter volume monitor")
                self._pulse.set_poll_func(self._poll)
                self._pulse.event_callback_set(
                    lambda event: QTimer.singleShot(0, self, self._refresh)
                )
                self._pulse.event_mask_set("sink")
                sinks = self._pulse.sink_list()
                sink = next(
                    (item for item in sinks if item.name == self._device_name),
                    None,
                )
                if sink is None:
                    sink = next(
                        (
                            item
                            for item in sinks
                            if item.description == self._description
                        ),
                        None,
                    )
                if sink is None:
                    raise RuntimeError(
                        self.tr("Failed to find audio device for volume monitoring")
                    )
                self._index: int = sink.index
                mute = bool(sink.mute)
                volume = float(max(sink.volume.values, default=0.0))
                self._state = (mute, volume)
            except BaseException:
                self._cleanup()
                self._mutex.unlock()
                raise
            gain: float = 0.0 if mute else volume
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
            if is_running:
                self._cleanup()
        finally:
            self._mutex.unlock()
            if is_running:
                self.finished.emit()
