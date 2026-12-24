"""Network Settings page."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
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

        layout.addWidget(QLabel("Detected Usable Shop Network Adapters:"))
        self.adapters_table = QTableWidget(0, 5)
        self.adapters_table.setHorizontalHeaderLabels(["Adapter", "Type", "IPv4 Address", "Gateway", "Preferred"])
        self.adapters_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.adapters_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.adapters_table.verticalHeader().setVisible(False)
        self.adapters_table.setMaximumHeight(160)
        layout.addWidget(self.adapters_table)

        layout.addWidget(QLabel("Authorized POS Origins (CORS):"))
        self.origins_box = QPlainTextEdit("\n".join(settings.allowed_origins))
        self.origins_box.setReadOnly(True)
        self.origins_box.setMaximumHeight(95)
        layout.addWidget(self.origins_box)

        note = QLabel("Shop LAN IPv4 is automatically monitored; if DHCP changes your PC IP, mobile pairing info updates automatically.")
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

    def update_lan_ip(self, lan_ip: str, port: int, iface: str = "", usable_ips: list[dict] | None = None) -> None:
        iface_tag = f" ({iface})" if iface else ""
        self.lan_label.setText(f"Preferred Shop LAN IPv4: {lan_ip}{iface_tag}   |   API Port: {port}")
        if usable_ips is not None:
            self.adapters_table.setRowCount(len(usable_ips))
            for i, row in enumerate(usable_ips):
                self.adapters_table.setItem(i, 0, QTableWidgetItem(row.get("name", "")))
                self.adapters_table.setItem(i, 1, QTableWidgetItem(row.get("kind", "").upper()))
                self.adapters_table.setItem(i, 2, QTableWidgetItem(row.get("ip", "")))
                self.adapters_table.setItem(i, 3, QTableWidgetItem("Yes" if row.get("has_gateway") else "No"))
                self.adapters_table.setItem(i, 4, QTableWidgetItem("Preferred" if row.get("is_preferred") else ""))
