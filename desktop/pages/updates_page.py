"""Updates page with manual check, channel selection, and background auto-update status."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app import __version__


class UpdatesPage(QWidget):
    """Displays installed version, update channel, and zero-touch updater status."""

    check_updates_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        title = QLabel("Updates")
        title.setObjectName("PageTitle")
        sub = QLabel("Automatic background updates with Ed25519 signature + SHA-256 verification and rollback")
        sub.setObjectName("PageSubtitle")
        root.addWidget(title)
        root.addWidget(sub)

        card = QFrame()
        card.setObjectName("Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        layout.addWidget(QLabel(f"Installed Version: v{__version__}"))
        row = QHBoxLayout()
        row.addWidget(QLabel("Update Channel:"))
        self.channel_combo = QComboBox()
        self.channel_combo.addItems(["stable", "beta"])
        row.addWidget(self.channel_combo)
        row.addSpacing(16)
        self.auto_check = QCheckBox("Install verified updates automatically in background")
        self.auto_check.setChecked(True)
        row.addWidget(self.auto_check)
        row.addStretch(1)
        layout.addLayout(row)

        self.status_label = QLabel("Ready to check for updates.")
        self.status_label.setObjectName("MutedText")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.check_btn = QPushButton("Check for Updates")
        self.check_btn.setObjectName("PrimaryBtn")
        self.check_btn.clicked.connect(self.check_updates_requested.emit)
        layout.addWidget(self.check_btn)

        root.addWidget(card)
        root.addStretch(1)

    def set_status(self, text: str) -> None:
        self.status_label.setText(text)
