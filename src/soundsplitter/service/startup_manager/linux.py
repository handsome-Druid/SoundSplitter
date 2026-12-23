from configparser import ConfigParser
from io import StringIO
from logging import getLogger
from typing import override

from PySide6.QtCore import (
    Property,
    QCoreApplication,
    QDir,
    QFile,
    QIODevice,
    QObject,
    QSaveFile,
    QStandardPaths,
    Signal,
)

_logger = getLogger(name=__name__)


class StartupManager(QObject):
    directory = QDir(
        path=QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.ConfigLocation
        )
    )
    if not directory.mkpath("autostart"):
        raise OSError("Cannot create autostart directory")
    _startup_file = QFile(directory.filePath("autostart/SoundSplitter.desktop"))
    _notify = Signal()

    @override
    def __init__(
        self, /, parent: QObject | None = None, objectName: str | None = None
    ) -> None:
        super().__init__(parent, objectName=objectName)
        executable: str = QCoreApplication.applicationFilePath()
        self._desktop_entry: dict[str, str] = {
            "Type": "Application",
            "Name": "SoundSplitter",
            "Exec": '/usr/bin/env pw-jack "'
            + (
                executable.replace("\\", "\\\\\\\\")
                .replace('"', '\\\\"')
                .replace("`", "\\\\`")
                .replace("$", "\\\\$")
                .replace("%", "%%")
            )
            + '" --hide',
            "TryExec": executable,
            "Terminal": "false",
        }
        settings = ConfigParser(interpolation=None)
        settings.optionxform = lambda optionstr: optionstr
        settings.read(filenames=self._startup_file.fileName(), encoding="utf-8")
        if self.enabled and (
            settings.defaults()
            or settings.sections() != ["Desktop Entry"]
            or dict(settings["Desktop Entry"]) != self._desktop_entry
        ):
            _logger.info(
                self.tr("Updating outdated startup entry %r."),
                self._startup_file.fileName(),
            )
            self.enabled = True  # ty: ignore[invalid-assignment]

    @Property(bool, notify=_notify)
    def enabled(self) -> bool:
        return self._startup_file.exists()

    @enabled.setter
    def enabled(self, value: bool, /) -> None:
        if value:
            settings = ConfigParser(interpolation=None)
            settings.optionxform = lambda optionstr: optionstr
            settings["Desktop Entry"] = self._desktop_entry
            with StringIO() as buffer:
                settings.write(fp=buffer, space_around_delimiters=False)
                content: bytes = buffer.getvalue().encode()
            file = QSaveFile(self._startup_file.fileName())
            if not file.open(QIODevice.OpenModeFlag.WriteOnly):
                raise OSError(file.errorString())
            if file.write(content) != len(content):
                error: str = file.errorString()
                file.cancelWriting()
                raise OSError(error)
            if not file.commit():
                raise OSError(file.errorString())
            _logger.info(
                self.tr("Enabled launch on startup (%r)."),
                self._startup_file.fileName(),
            )
        else:
            if self._startup_file.exists() and not self._startup_file.remove():
                raise OSError(self._startup_file.errorString())
            _logger.info(msg=self.tr("Disabled launch on startup."))
        self._notify.emit()
