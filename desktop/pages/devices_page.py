"""Mobile Devices page (Phase 1 view; Phase 3 adds full rename/revoke & LAN auto-discovery)."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class DevicesPage(QWidget):
    """Manage paired mobile & desktop POS devices."""

    pair_code_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        head = QHBoxLayout()
        col = QVBoxLayout()
        title = QLabel("Mobile Devices")
        title.setObjectName("PageTitle")
        sub = QLabel("One-time QR pairing and authorized shop devices")
        sub.setObjectName("PageSubtitle")
        col.addWidget(title)
        col.addWidget(sub)
        head.addLayout(col, 1)

        btn = QPushButton("Generate Pairing Code")
        btn.setObjectName("GoldBtn")
        btn.clicked.connect(self.pair_code_requested.emit)
        head.addWidget(btn)
        root.addLayout(head)

        card = QFrame()
        card.setObjectName("Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)
        self.info_label = QLabel(
            "Paired devices use long-lived revocable credentials stored in SQLite.\n"
            "Full device rename/revoke controls and automatic DHCP LAN discovery will be wired in Phases 4 & 5."
        )
        self.info_label.setWordWrap(True)
        layout.addWidget(self.info_label)
        root.addWidget(card)
        root.addStretch(1)
