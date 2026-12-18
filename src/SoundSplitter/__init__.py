from os import environ
from sys import argv, exit
from typing import NoReturn, cast
lazy from pathlib import Path

from PySide6.QtCore import QObject, SignalInstance
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine, QQmlError
from PySide6.QtQuickControls2 import QQuickStyle

from soundsplitter.service import Logger, Splitter, StartupManager, VolumeManager

from . import resources_rc as resources_rc


def main() -> NoReturn:
    app = QGuiApplication(argv)
    Logger(parent=app)
    app.setOrganizationName("SoundSplitter")
    app.setApplicationName(app.organizationName())
    app.setWindowIcon(QIcon(":/asset/icon.svg"))
    environ["QT_QUICK_CONTROLS_MATERIAL_VARIANT"] = "Dense"
    QQuickStyle.setStyle("Material")
    engine = QQmlApplicationEngine(parent=app)
    engine.setInitialProperties(
        {
            "splitter": Splitter(parent=app),
            "startupManager": StartupManager(parent=app),
            "volumeManager": VolumeManager(parent=app),
        }
    )
    engine.load(
        ":/main.qml"
        if "__compiled__" in globals()
        else Path(__file__).parent / "main.qml"
    )
    root_objects: list[QObject] = engine.rootObjects()
    if not root_objects:
        exit(-1)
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
