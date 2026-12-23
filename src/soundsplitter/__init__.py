from os import environ
from sys import argv, exit, platform
from typing import NoReturn, cast

from PySide6.QtCore import QFileInfo, QObject, SignalInstance
from PySide6.QtQml import QQmlApplicationEngine, QQmlError
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication

from soundsplitter.service import *


def main() -> NoReturn:
    app = QApplication(argv)
    Logger(parent=app)
    app.setOrganizationName("SoundSplitter")
    app.setApplicationName(app.organizationName())
    daemon = Daemon(parent=app)
    if platform == "linux":
        cable_manager = CableManager(parent=app)
    try:
        environ["QT_QUICK_CONTROLS_MATERIAL_VARIANT"] = "Dense"
        QQuickStyle.setStyle("Material")
        engine = QQmlApplicationEngine(parent=app)
        engine.setInitialProperties(
            {
                "compiled": "__compiled__" in globals(),
                "daemon": daemon,
                "splitter": Splitter(parent=app),
                "startupManager": StartupManager(parent=app),
                "volumeManager": VolumeManager(parent=app),
            }
        )
        engine.load(QFileInfo(__file__).dir().filePath("qml/main.qml"))
        root_objects: list[QObject] = engine.rootObjects()
        if not root_objects:
            exit(1)
        assert hasattr(root_objects[0], "warning") and isinstance(
            root_objects[0].warning, SignalInstance
        )
        engine.warnings.connect(
            lambda warnings: [
                root_objects[0].warning.emit(  # ty: ignore[missing-attribute]
                    warning.messageType().name,
                    warning.description(),
                    warning.toString(),
                )
                for warning in cast(typ=list[QQmlError], val=warnings)
            ]
        )
        exit(app.exec())
    finally:
        if "cable_manager" in locals():
            cable_manager.stop()
