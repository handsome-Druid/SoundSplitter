import sys
import threading
from copy import copy
from logging import (
    CRITICAL,
    DEBUG,
    ERROR,
    INFO,
    WARNING,
    Formatter,
    LogRecord,
    StreamHandler,
    basicConfig,
    captureWarnings,
    getLogger,
)
from logging.handlers import RotatingFileHandler
from types import TracebackType
from typing import ClassVar, TextIO, override

import av.logging
from PySide6.QtCore import (
    QCoreApplication,
    QDir,
    QObject,
    QStandardPaths,
    QtMsgType,
    Signal,
    qInstallMessageHandler,
)


class Logger(QObject):
    _levels: ClassVar[dict[QtMsgType, int]] = {
        QtMsgType.QtDebugMsg: DEBUG,
        QtMsgType.QtInfoMsg: INFO,
        QtMsgType.QtWarningMsg: WARNING,
        QtMsgType.QtCriticalMsg: ERROR,
        QtMsgType.QtFatalMsg: CRITICAL,
    }
    errorString = Signal(str)

    class _Formatter(Formatter):
        @override
        def format(self, record: LogRecord) -> str:
            colors: dict[int, str] = {
                DEBUG: "\033[36m",
                INFO: "\033[32m",
                WARNING: "\033[33m",
                ERROR: "\033[31m",
                CRITICAL: "\033[35m",
            }
            record: LogRecord = copy(x=record)
            record.levelname = (
                f"{colors.get(record.levelno, '')}{record.levelname:^7}\033[0m"
            )
            return super().format(record)

    def __init__(
        self,
        /,
        parent: QObject | None = None,
        *,
        objectName: str | None = None,
    ) -> None:
        super().__init__(parent, objectName=objectName)
        stream_handler: StreamHandler[TextIO] = StreamHandler()
        stream_handler.setFormatter(
            fmt=self._Formatter(
                fmt="%(asctime)s | %(levelname)s | %(name)s: %(message)s",
                datefmt="%H:%M:%S",
            )
        )
        app: QCoreApplication | None = QCoreApplication.instance()
        assert app is not None
        logs_dir = QDir(
            path=f"{QStandardPaths.writableLocation(QStandardPaths.StandardLocation.StateLocation)}/logs"
        )
        if not logs_dir.mkpath("."):
            raise OSError(
                self.tr("Failed to create logs directory: {}").format(logs_dir.path())
            )
        rotating_file_handler = RotatingFileHandler(
            filename=logs_dir.filePath(f"{app.applicationName()}.log"),
            maxBytes=1024 * 1024,
            backupCount=5,
            encoding="utf-8",
        )
        rotating_file_handler.setFormatter(
            fmt=Formatter(
                fmt="%(asctime)s | %(levelname)-7s [%(name)s] %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
        if "--debug" in sys.argv:
            sys.argv.remove("--debug")
            self._debug = True
            basicConfig(level=DEBUG, handlers=(stream_handler, rotating_file_handler))
            av.logging.set_level(level=av.logging.VERBOSE)
            getLogger(name="libav").setLevel(
                level=av.logging.adapt_level(level=av.logging.VERBOSE)
            )
        else:
            self._debug = False
            basicConfig(level=INFO, handlers=(stream_handler, rotating_file_handler))
            av.logging.set_level(level=av.logging.INFO)
            getLogger(name="libav").setLevel(
                level=av.logging.adapt_level(level=av.logging.INFO)
            )
        qInstallMessageHandler(
            lambda msg_type, context, message: getLogger(name=context.category).log(
                level=self._levels[msg_type], msg=message
            )
        )
        captureWarnings(capture=True)
        sys.excepthook = self._sys_excepthook
        threading.excepthook = self._threading_excepthook

    def _category(self, watched: QObject) -> str:
        parts: list[str] = []
        parent: QObject | None = watched
        while parent is not None:
            parts.append(parent.objectName() or parent.metaObject().className())
            parent: QObject | None = parent.parent()
        return ".".join(reversed(parts))

    def _sys_excepthook(
        self,
        *exc_info: *tuple[type[BaseException], BaseException, TracebackType | None],
    ) -> None:
        getLogger(name="sys").error(msg="", exc_info=exc_info)
        self.errorString.emit(str(object=exc_info[1]))

    def _threading_excepthook(self, args: threading.ExceptHookArgs) -> None:
        assert args.exc_value is not None
        getLogger(name="threading").error(
            msg="", exc_info=(args.exc_type, args.exc_value, args.exc_traceback)
        )
        self.errorString.emit(str(object=args.exc_value))
