from os import environ
from sys import argv, exit
from typing import NoReturn
lazy from pathlib import Path

from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

from soundsplitter.service import Logger, Splitter, StartupManager, VolumeManager

from . import resources_rc as resources_rc


def main() -> NoReturn:
    app = QGuiApplication(argv)
    app.setOrganizationName("SoundSplitter")
    app.setApplicationName(app.organizationName())
    app.setWindowIcon(QIcon(":/asset/icon.svg"))
    environ["QT_QUICK_CONTROLS_MATERIAL_VARIANT"] = "Dense"
    QQuickStyle.setStyle("Material")
    engine = QQmlApplicationEngine(parent=app)
    engine.setInitialProperties(
        {
            "logger": Logger(parent=app),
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
    if not engine.rootObjects():
        exit(-1)
    exit(app.exec())
