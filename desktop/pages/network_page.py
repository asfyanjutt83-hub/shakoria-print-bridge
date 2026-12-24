"""Network Settings page."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.config import Settings
from desktop.startup import is_startup_enabled, set_startup_enabled


class NetworkPage(QWidget):
    """Displays LAN IP, bind host/port, Windows startup toggle, and authorized POS origins."""

    restart_service_requested = Signal()

    def __init__(self, settings: Settings) -> None:
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        title = QLabel("Network Settings")
        title.setObjectName("PageTitle")
        sub = QLabel("LAN interface binding, API port, and authorized POS origins")
        sub.setObjectName("PageSubtitle")
        root.addWidget(title)
        root.addWidget(sub)

        card = QFrame()
        card.setObjectName("Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)

        self.lan_label = QLabel(f"Bind Host: {settings.host}   |   API Port: {settings.port}")
        self.lan_label.setStyleSheet("font-weight: 700;")
        layout.addWidget(self.lan_label)

        layout.addWidget(QLabel("Authorized POS Origins (CORS):"))
        self.origins_box = QPlainTextEdit("\n".join(settings.allowed_origins))
        self.origins_box.setReadOnly(True)
        self.origins_box.setMaximumHeight(110)
        layout.addWidget(self.origins_box)

        note = QLabel("Automatic multi-adapter Wi-Fi/Ethernet IP discovery and DHCP change tracking will be added in Phase 4.")
        note.setObjectName("MutedText")
        note.setWordWrap(True)
        layout.addWidget(note)

        # Windows background operation controls
        controls = QHBoxLayout()
        self.startup_checkbox = QCheckBox("Start Shakoria Print Bridge automatically with Windows")
        self.startup_checkbox.setChecked(is_startup_enabled())
        self.startup_checkbox.toggled.connect(self._on_startup_toggled)
        controls.addWidget(self.startup_checkbox, 1)

        self.restart_btn = QPushButton("Restart Print Service")
        self.restart_btn.clicked.connect(self.restart_service_requested.emit)
        controls.addWidget(self.restart_btn)
        layout.addLayout(controls)

        root.addWidget(card)
        root.addStretch(1)

    def _on_startup_toggled(self, checked: bool) -> None:
        set_startup_enabled(checked)

    def update_lan_ip(self, lan_ip: str, port: int) -> None:
        self.lan_label.setText(f"Detected Shop LAN IPv4: {lan_ip}   |   API Port: {port}")
