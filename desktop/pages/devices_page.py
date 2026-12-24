"""Mobile Devices page — view, rename, revoke, and security-reset paired devices."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class DevicesPage(QWidget):
    """Manage permanently paired mobile & desktop POS devices."""

    pair_code_requested = Signal()
    refresh_requested = Signal()
    rename_requested = Signal(str, str)
    revoke_requested = Signal(str, str)
    reset_all_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        head = QHBoxLayout()
        col = QVBoxLayout()
        title = QLabel("Mobile & Paired Devices")
        title.setObjectName("PageTitle")
        sub = QLabel("One-time QR pairing with persistent revocable device credentials")
        sub.setObjectName("PageSubtitle")
        col.addWidget(title)
        col.addWidget(sub)
        head.addLayout(col, 1)

        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self.refresh_requested.emit)
        pair_btn = QPushButton("Generate Pairing QR")
        pair_btn.setObjectName("GoldBtn")
        pair_btn.clicked.connect(self.pair_code_requested.emit)
        head.addWidget(refresh_btn)
        head.addWidget(pair_btn)
        root.addLayout(head)

        card = QFrame()
        card.setObjectName("Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["Device ID", "Name", "Type", "Paired At", "Last Seen", "Status"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(self.table)

        actions = QHBoxLayout()
        rename_btn = QPushButton("Rename Selected")
        rename_btn.clicked.connect(self._on_rename)
        revoke_btn = QPushButton("Revoke Selected")
        revoke_btn.clicked.connect(self._on_revoke)
        reset_btn = QPushButton("Security Reset All")
        reset_btn.clicked.connect(self.reset_all_requested.emit)
        actions.addWidget(rename_btn)
        actions.addWidget(revoke_btn)
        actions.addStretch(1)
        actions.addWidget(reset_btn)
        layout.addLayout(actions)

        root.addWidget(card, 1)

    def _selected_device(self) -> tuple[str, str] | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        id_item = self.table.item(row, 0)
        name_item = self.table.item(row, 1)
        if not id_item:
            return None
        return id_item.text(), (name_item.text() if name_item else "")

    def _on_rename(self) -> None:
        sel = self._selected_device()
        if sel:
            self.rename_requested.emit(*sel)

    def _on_revoke(self) -> None:
        sel = self._selected_device()
        if sel:
            self.revoke_requested.emit(*sel)

    def update_devices(self, devices: list[dict]) -> None:
        self.table.setRowCount(len(devices))
        for i, d in enumerate(devices):
            self.table.setItem(i, 0, QTableWidgetItem(d.get("id", "")))
            self.table.setItem(i, 1, QTableWidgetItem(d.get("name", "")))
            self.table.setItem(i, 2, QTableWidgetItem(d.get("device_type", "")))
            self.table.setItem(i, 3, QTableWidgetItem(d.get("created_at", "")[:19].replace("T", " ")))
            self.table.setItem(i, 4, QTableWidgetItem(d.get("last_seen_at", "")[:19].replace("T", " ")))
            self.table.setItem(i, 5, QTableWidgetItem("REVOKED" if d.get("revoked") else "ACTIVE"))
