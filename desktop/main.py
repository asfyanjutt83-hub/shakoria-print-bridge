"""Entry point for Shakoria Print Bridge Desktop Edition GUI."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from desktop.main_window import MainWindow
from desktop.theme import APP_QSS


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Shakoria Print Bridge")
    app.setStyleSheet(APP_QSS)
    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
