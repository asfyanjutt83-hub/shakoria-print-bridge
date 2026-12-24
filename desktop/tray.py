"""System tray icon and icon generator for Shakoria Print Bridge."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon, QWidget


def create_brand_icon(size: int = 64) -> QIcon:
    """Generate a crisp Shakoria deep-green & gold tray/window icon."""
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Rounded forest-green badge with gold border
    painter.setBrush(QColor("#14432F"))
    painter.setPen(QColor("#C89B3C"))
    painter.drawRoundedRect(2, 2, size - 4, size - 4, 14, 14)

    # Gold "S" monogram
    painter.setPen(QColor("#F6EBD2"))
    font = QFont("Segoe UI", int(size * 0.5), QFont.Weight.Bold)
    painter.setFont(font)
    painter.drawText(pix.rect(), Qt.AlignmentFlag.AlignCenter, "S")
    painter.end()
    return QIcon(pix)


class BridgeTrayIcon(QSystemTrayIcon):
    """Windows system tray icon with full Shakoria Print Bridge menu."""

    open_dashboard_requested = Signal()
    test_print_requested = Signal()
    mobile_pairing_requested = Signal()
    settings_requested = Signal()
    check_updates_requested = Signal()
    restart_service_requested = Signal()
    exit_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(create_brand_icon(), parent)
        self.setToolTip("Shakoria Print Bridge")

        menu = QMenu(parent)
        self.act_open = QAction("Open Dashboard", menu)
        self.act_test = QAction("Test Print", menu)
        self.act_pair = QAction("Mobile Pairing", menu)
        self.act_settings = QAction("Settings", menu)
        self.act_updates = QAction("Check for Updates", menu)
        self.act_restart = QAction("Restart Print Service", menu)
        self.act_exit = QAction("Exit", menu)

        self.act_open.triggered.connect(self.open_dashboard_requested.emit)
        self.act_test.triggered.connect(self.test_print_requested.emit)
        self.act_pair.triggered.connect(self.mobile_pairing_requested.emit)
        self.act_settings.triggered.connect(self.settings_requested.emit)
        self.act_updates.triggered.connect(self.check_updates_requested.emit)
        self.act_restart.triggered.connect(self.restart_service_requested.emit)
        self.act_exit.triggered.connect(self.exit_requested.emit)

        menu.addAction(self.act_open)
        menu.addSeparator()
        menu.addAction(self.act_test)
        menu.addAction(self.act_pair)
        menu.addAction(self.act_settings)
        menu.addAction(self.act_updates)
        menu.addSeparator()
        menu.addAction(self.act_restart)
        menu.addAction(self.act_exit)

        self.setContextMenu(menu)
        self.activated.connect(self._on_activated)

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.open_dashboard_requested.emit()
