from sys import argv
from typing import override

from PySide6.QtCore import Property, QCoreApplication, QObject, QSettings, Signal


class StartupManager(QObject):
    _startup_command: str = '"' + argv[0] + '" --hide'
    _settings = QSettings(
        r"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run",
        QSettings.Format.NativeFormat,
    )
    _notify = Signal()

    @override
    def __init__(
        self, /, parent: QObject | None = None, objectName: str | None = None
    ) -> None:
        super().__init__(parent, objectName=objectName)
        app: QCoreApplication | None = QCoreApplication.instance()
        assert app is not None
        if (
            self.enabled
            and self._settings.value(app.applicationName()) != self._startup_command
        ):
            self._settings.setValue(app.applicationName(), self._startup_command)

    @Property(bool, notify=_notify)
    def enabled(self) -> bool:
        app: QCoreApplication | None = QCoreApplication.instance()
        assert app is not None
        return self._settings.contains(app.applicationName())

    @enabled.setter
    def enabled(self, value: bool, /) -> None:
        app: QCoreApplication | None = QCoreApplication.instance()
        assert app is not None
        if value:
            self._settings.setValue(app.applicationName(), self._startup_command)
        else:
            self._settings.remove(app.applicationName())
        self._notify.emit()
