from logging import getLogger
from sys import platform
from typing import override

from PySide6.QtCore import (
    QMetaObject,
    QMutex,
    QObject,
    QSettings,
    Qt,
    QThread,
    Signal,
    Slot,
)
from shiboken6 import isValid

from soundsplitter.core import Stereo, VolumeMonitor

_logger = getLogger(name=__name__)


class Splitter(QObject):
    finished = Signal()
    _stereo_exit = Signal()

    @override
    def __init__(
        self, /, parent: QObject | None = None, *, objectName: str | None = None
    ) -> None:
        super().__init__(parent, objectName=objectName)
        self._mutex = QMutex()
        self._thread = self._Thread(parent=self)
        self._settings = QSettings(parent=self)

    @Slot()
    def start(self):
        try:
            if not self._mutex.try_lock():
                return
            if self._thread.isRunning():
                raise RuntimeError(
                    self.tr("Previous shutdown cleanup is incomplete; retrying cleanup")
                )
            self._stereo = Stereo()
            self._stereo_conn: QMetaObject.Connection = self._stereo.finished.connect(
                self.stop
            )
            self._stereo.moveToThread(self._thread)
            self._thread_conn: QMetaObject.Connection = self._thread.started.connect(
                self._stereo.start,
                type=Qt.ConnectionType.DirectConnection,
            )
            self._thread.finished.connect(self._stereo.deleteLater)
            self._exit_conn: QMetaObject.Connection = self._stereo_exit.connect(
                self._stereo.stop
            )
            self._thread.start()
            if self._settings.value("volume"):
                self._volume = VolumeMonitor(self._stereo.volume)
                self._volume_conn: QMetaObject.Connection = (
                    self._volume.finished.connect(self.stop)
                )
                self._volume.start()
            _logger.info(
                self.tr(
                    "Splitting started (source=%r, left=%r, right=%r, volume=%r, "
                    "left_latency_ms=%s, right_latency_ms=%s)."
                ),
                self._settings.value("source"),
                self._settings.value("left"),
                self._settings.value("right"),
                self._settings.value("volume"),
                self._settings.value("left_latency_ms"),
                self._settings.value("right_latency_ms"),
            )
        except BaseException:
            self.stop()
            raise

    @Slot()
    def stop(self):
        is_running: bool = not self._mutex.try_lock()
        try:
            self._thread.requestInterruption()
            if hasattr(self, "_thread_conn"):
                self._thread.started.disconnect(self._thread_conn)
                del self._thread_conn
            try:
                if hasattr(self, "_stereo") and isValid(self._stereo):
                    if hasattr(self, "_stereo_conn"):
                        self._stereo.finished.disconnect(self._stereo_conn)
                        del self._stereo_conn
                    if hasattr(self, "_exit_conn"):
                        self._stereo_exit.emit()
                        self._stereo_exit.disconnect(self._exit_conn)
                        del self._exit_conn
                    else:
                        self._stereo.stop()
                        self._stereo.deleteLater()
                    del self._stereo
            finally:
                if not self._thread.wait(1000):
                    self._thread.quit()
                    self._thread.finished.connect(self._thread.deleteLater)
                    _logger.warning(msg=self.tr("Failed to clean up the audio thread"))
                    self._thread = self._Thread(parent=self)
                if hasattr(self, "_volume") and isValid(self._volume):
                    try:
                        if hasattr(self, "_volume_conn"):
                            self._volume.finished.disconnect(self._volume_conn)
                            del self._volume_conn
                        self._volume.stop()
                    finally:
                        self._volume.deleteLater()
        finally:
            self._mutex.unlock()
            if is_running:
                _logger.info(msg=self.tr("Splitting stopped."))
                self.finished.emit()

    class _Thread(QThread):
        if platform == "win32":

            @override
            def run(self) -> None:
                from ctypes import (
                    POINTER,
                    FormatError,
                    WinDLL,
                    byref,
                    c_bool,
                    c_ulong,
                    c_void_p,
                    c_wchar_p,
                    get_last_error,
                )

                avrt = WinDLL(name="avrt", use_last_error=True)
                avrt.AvSetMmThreadCharacteristicsW.restype = c_void_p
                avrt.AvSetMmThreadCharacteristicsW.argtypes = [
                    c_wchar_p,
                    POINTER(cls=c_ulong),
                ]
                handle: int | None = avrt.AvSetMmThreadCharacteristicsW(
                    "Pro Audio", byref(c_ulong())
                )
                if handle is None:
                    error_code: int = get_last_error()
                    _logger.warning(
                        self.tr(
                            "MMCSS registration failed (Windows error %s: %s); "
                            "the thread will run at normal priority"
                        ),
                        error_code,
                        FormatError(error_code).strip(),
                    )
                try:
                    super().run()
                finally:
                    if handle is not None:
                        avrt.AvRevertMmThreadCharacteristics.restype = c_bool
                        avrt.AvRevertMmThreadCharacteristics.argtypes = [c_void_p]
                        avrt.AvRevertMmThreadCharacteristics(c_void_p(handle))

        elif platform == "linux":

            @override
            def run(self) -> None:
                from resource import (
                    RLIM_INFINITY,
                    RLIMIT_RTTIME,
                    getrlimit,
                    setrlimit,
                )
                from threading import get_native_id

                from PySide6.QtCore import Q_ARG
                from PySide6.QtDBus import (
                    QDBusConnection,
                    QDBusInterface,
                    QDBusMessage,
                    QDBusVariant,
                )

                service = "org.freedesktop.RealtimeKit1"
                path = "/org/freedesktop/RealtimeKit1"
                bus: QDBusConnection = QDBusConnection.systemBus()
                properties = QDBusInterface(
                    service,
                    path,
                    interface="org.freedesktop.DBus.Properties",
                    connection=bus,
                )
                reply: QDBusMessage = properties.call("Get", service, "RTTimeUSecMax")
                error: str | None = None
                if reply.type() == QDBusMessage.MessageType.ErrorMessage:
                    error = reply.errorMessage()
                else:
                    value = reply.arguments()[0]
                    if isinstance(value, QDBusVariant):
                        value = value.variant()
                    maximum = int(value)
                    soft, hard = getrlimit(RLIMIT_RTTIME)
                    if hard == RLIM_INFINITY or hard > maximum:
                        error = (
                            f"RLIMIT_RTTIME hard limit {hard} exceeds RTKit maximum "
                            f"{maximum}; refusing to lower the hard limit without "
                            "explicit consent"
                        )
                    else:
                        limit: int = hard if soft == RLIM_INFINITY else min(soft, hard)
                        try:
                            if limit != soft:
                                setrlimit(RLIMIT_RTTIME, (limit, hard))
                        except OSError, ValueError:
                            _logger.exception(
                                msg=(
                                    "RTKit realtime scheduling failed; "
                                    "the audio thread will run at normal priority."
                                )
                            )
                        else:
                            rtkit = QDBusInterface(
                                service, path, interface=service, connection=bus
                            )
                            if not rtkit.isValid():
                                error: str = rtkit.lastError().message()
                            else:
                                try:
                                    invoked: bool = QMetaObject.invokeMethod(
                                        rtkit,
                                        "MakeThreadRealtime",
                                        Qt.ConnectionType.DirectConnection,
                                        Q_ARG("qulonglong", get_native_id()),
                                        Q_ARG("uint", 5),
                                    )
                                except RuntimeError:
                                    _logger.exception(
                                        msg=(
                                            "RTKit realtime scheduling failed; "
                                            "the audio thread will run at normal priority."
                                        )
                                    )
                                else:
                                    if rtkit.lastError().isValid():
                                        error: str = rtkit.lastError().message()
                                    elif not invoked:
                                        error = "Could not invoke MakeThreadRealtime"
                if error is not None:
                    _logger.warning(
                        "RTKit realtime scheduling failed; "
                        "the audio thread will run at normal priority: %s",
                        error,
                    )

                super().run()
