from json import dumps
from logging import getLogger
from os import environ
from typing import override

from PySide6.QtCore import (
    QEventLoop,
    QMetaObject,
    QObject,
    QProcess,
    QSettings,
    QTimer,
    Slot,
)
from PySide6.QtMultimedia import QMediaDevices

_logger = getLogger(name=__name__)


class CableManager(QObject):
    _NAME: str = "CABLE Input (SoundSplitter)"

    @override
    def __init__(
        self, /, parent: QObject | None = None, *, objectName: str | None = None
    ) -> None:
        super().__init__(parent, objectName=objectName)
        environ["PIPEWIRE_PROPS"] = (
            "{ "
            + environ.get(key="PIPEWIRE_PROPS", default="")
            .strip()
            .removeprefix("{")
            .removesuffix("}")
            + " jack.show-monitor=true jack.merge-monitor=true "
            + "jack.short-name=false jack.filter-name=true jack.filter-char=_ "
            + "node.dont-move=true }"
        )
        self._process = QProcess(parent=self)
        devices = QMediaDevices()
        loop = QEventLoop()
        timeout = QTimer(singleShot=True)

        devices.audioOutputsChanged.connect(
            lambda: (
                any(
                    device.description() == self._NAME
                    for device in devices.audioOutputs()
                )
                and loop.quit()
            )
        )
        finished_conn: QMetaObject.Connection = self._process.finished.connect(
            loop.quit
        )
        timeout.timeout.connect(loop.quit)
        try:
            self._process.start(
                "pw-cli",
                arguments=[
                    "-m",
                    "create-node",
                    "adapter",
                    dumps(
                        obj={
                            "factory.name": "support.null-audio-sink",
                            "node.name": "soundsplitter_cable_input",
                            "node.description": self._NAME,
                            "node.nick": self._NAME,
                            "application.name": self._NAME,
                            "media.class": "Audio/Sink",
                            "audio.position": ["FL", "FR"],
                            "object.linger": False,
                            "adapter.auto-port-config": {
                                "mode": "dsp",
                                "monitor": True,
                                "position": "preserve",
                            },
                        }
                    ),
                ],
            )
            if not self._process.waitForStarted():
                raise RuntimeError(self._process.errorString())
            timeout.start(10_000)
            if (
                not any(
                    device.description() == self._NAME
                    for device in devices.audioOutputs()
                )
                and self._process.state() == QProcess.ProcessState.Running
            ):
                loop.exec()
            timeout.stop()
            if self._process.state() != QProcess.ProcessState.Running:
                raise RuntimeError(
                    bytes(self._process.readAllStandardError().data()).decode(
                        errors="replace"
                    )
                )
            if not any(
                device.description() == self._NAME for device in devices.audioOutputs()
            ):
                raise RuntimeError(
                    self.tr("PipeWire audio output did not appear within 10 seconds")
                )
            settings = QSettings()
            settings.setValue("loopback", True)
            settings.setValue("source", self._NAME)
            if not settings.contains("volume"):
                settings.setValue("volume", self._NAME)
            _logger.info(
                self.tr("Virtual cable %r created (pid=%d)."),
                self._NAME,
                self._process.processId(),
            )
        except BaseException:
            self.stop()
            raise
        finally:
            timeout.stop()
            self._process.finished.disconnect(finished_conn)

    @Slot()
    def stop(
        self,
        /,
    ) -> None:
        if (
            hasattr(self, "_process")
            and self._process.state() != QProcess.ProcessState.NotRunning
        ):
            self._process.kill()
            if self._process.waitForFinished(msecs=1000):
                _logger.info(self.tr("Virtual cable %r stopped."), self._NAME)
            else:
                _logger.warning(
                    self.tr("Timed out waiting for virtual cable %r process to exit."),
                    self._NAME,
                )
