"""Updates page."""

from __future__ import annotations

from PySide6.QtWidgets import (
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

    def __init__(self) -> None:
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        title = QLabel("Updates")
        title.setObjectName("PageTitle")
        sub = QLabel("Automatic background updates with SHA-256 verification and rollback")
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
        row.addStretch(1)
        layout.addLayout(row)

        self.status_label = QLabel("Zero-touch GitHub Releases background updater will be enabled in Phase 9.")
        self.status_label.setObjectName("MutedText")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        btn = QPushButton("Check for Updates")
        btn.setEnabled(False)
        layout.addWidget(btn)

        root.addWidget(card)
        root.addStretch(1)
