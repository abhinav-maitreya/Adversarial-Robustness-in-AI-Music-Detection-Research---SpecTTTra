"""
Application entry point for SONICS Dataset Preparation Tool.
Configures High DPI scaling and launches PySide6 GUI.
"""

import sys
import os
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from app_gui import SonicsApp


def main():
    # Enable High DPI scaling for crisp display on Windows monitors
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("SONICS Dataset Processor")

    window = SonicsApp()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
