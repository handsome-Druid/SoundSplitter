from logging import getLogger
from sys import exit
from typing import override

from PySide6.QtCore import (
    QCoreApplication,
    QDir,
    QLockFile,
    QObject,
    QStandardPaths,
    QThread,
    Signal,
    Slot,
)
from PySide6.QtNetwork import QLocalServer, QLocalSocket
lazy from PySide6.QtWidgets import QMessageBox

_logger = getLogger(name=__name__)


class Daemon(QObject):
    requestShow = Signal()

    @override
    def __init__(
        self, /, parent: QObject | None = None, objectName: str | None = None
    ) -> None:
        super().__init__(parent, objectName=objectName)
        app: QCoreApplication | None = QCoreApplication.instance()
        assert app is not None
        application_name: str = app.applicationName()
        state_dir = QDir(
            path=QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.StateLocation
            )
        )
        if not state_dir.mkpath("."):
            QMessageBox.critical(
                None,
                application_name,
                self.tr(
                    f"Failed to create state directory {state_dir.absolutePath()!r}."
                ),
            )
            exit(1)
        self._lock_file = QLockFile(state_dir.filePath(f"{application_name}.lock"))
        self._lock_file.setStaleLockTime(0)
        if self._lock_file.tryLock(1000):
            self._server = QLocalServer(parent=self)
            if not self._server.listen(application_name):
                QMessageBox.critical(None, application_name, self._server.errorString())
                exit(1)
            self._server.newConnection.connect(self._on_new_connection)
            _logger.info(
                msg=self.tr(
                    f"Daemon started on {application_name!r}, listening for connections."
                )
            )
            return
        socket = QLocalSocket(parent=self)
        socket.connectToServer(application_name)
        if not socket.waitForConnected(msecs=1000):
            QMessageBox.critical(None, application_name, socket.errorString())
            exit(1)
        try:
            socket.write(b"SHOW")
            if not socket.waitForBytesWritten(msecs=1000):
                QMessageBox.critical(None, app.applicationName(), socket.errorString())
            else:
                QMessageBox.warning(
                    None,
                    application_name,
                    self.tr("Another instance of this application is already running."),
                )
        finally:
            socket.disconnectFromServer()
            exit(1)

    @Slot()
    def _on_new_connection(self) -> None:
        socket: QLocalSocket = self._server.nextPendingConnection()
        socket.readyRead.connect(lambda socket=socket: self._on_ready_read(socket))
        socket.disconnected.connect(socket.deleteLater)

    def _on_ready_read(self, socket: QLocalSocket) -> None:
        if socket.bytesAvailable() < 4:
            return
        match bytes(socket.read(4).data()):
            case b"EXIT":
                if QThread.currentThread().loopLevel() == 0:
                    exit()
                app: QCoreApplication | None = QCoreApplication.instance()
                assert app is not None
                app.exit()
            case b"SHOW":
                self.requestShow.emit()
            case _:
                ...
