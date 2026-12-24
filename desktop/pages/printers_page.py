"""Printer Settings page."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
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


class PrintersPage(QWidget):
    """Displays detected Windows printers and driver configuration."""

    test_print_requested = Signal()
    refresh_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        head = QHBoxLayout()
        col = QVBoxLayout()
        title = QLabel("Printer Settings")
        title.setObjectName("PageTitle")
        sub = QLabel("Detected Windows thermal printers, driver mode, and paper width")
        sub.setObjectName("PageSubtitle")
        col.addWidget(title)
        col.addWidget(sub)
        head.addLayout(col, 1)

        refresh_btn = QPushButton("Refresh Printers")
        refresh_btn.clicked.connect(self.refresh_requested.emit)
        test_btn = QPushButton("Test Print")
        test_btn.setObjectName("PrimaryBtn")
        test_btn.clicked.connect(self.test_print_requested.emit)
        head.addWidget(refresh_btn)
        head.addWidget(test_btn)
        root.addLayout(head)

        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(14, 12, 14, 12)
        card_layout.setSpacing(10)

        row = QHBoxLayout()
        row.addWidget(QLabel("Driver Mode:"))
        self.driver_combo = QComboBox()
        self.driver_combo.addItems(["raw (ESC/POS Thermal)", "gdi (Windows Driver)", "mock (File Output)"])
        row.addWidget(self.driver_combo)
        row.addSpacing(16)
        row.addWidget(QLabel("Paper Width:"))
        self.paper_combo = QComboBox()
        self.paper_combo.addItems(["80mm (576 dots)", "58mm (384 dots)"])
        row.addWidget(self.paper_combo)
        row.addStretch(1)
        card_layout.addLayout(row)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Printer Name", "Driver", "Port", "Status", "Default"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        card_layout.addWidget(self.table)

        root.addWidget(card, 1)

    def update_printers(self, printers: list[dict]) -> None:
        self.table.setRowCount(len(printers))
        for i, p in enumerate(printers):
            self.table.setItem(i, 0, QTableWidgetItem(p.get("name", "")))
            self.table.setItem(i, 1, QTableWidgetItem(p.get("driver_name", "")))
            self.table.setItem(i, 2, QTableWidgetItem(p.get("port_name", "")))
            self.table.setItem(i, 3, QTableWidgetItem(p.get("status", "")))
            self.table.setItem(i, 4, QTableWidgetItem("Yes" if p.get("is_default") else ""))
