"""About page."""

from __future__ import annotations

from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from app import __version__


class AboutPage(QWidget):
    """Application metadata and diagnostics summary."""

    def __init__(self) -> None:
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        title = QLabel("About Shakoria Print Bridge")
        title.setObjectName("PageTitle")
        sub = QLabel("Silent Local & Wi-Fi 80mm Thermal Receipt Printing for Shakoria POS")
        sub.setObjectName("PageSubtitle")
        root.addWidget(title)
        root.addWidget(sub)

        card = QFrame()
        card.setObjectName("Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(6)
        layout.addWidget(QLabel(f"Product: Shakoria Print Bridge Desktop Edition v{__version__}"))
        layout.addWidget(QLabel("Backend: FastAPI + Uvicorn + SQLite WAL + Pillow + pywin32 ESC/POS"))
        layout.addWidget(QLabel("Desktop UI: PySide6"))
        root.addWidget(card)
        root.addStretch(1)
