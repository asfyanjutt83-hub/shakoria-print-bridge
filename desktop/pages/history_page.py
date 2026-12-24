"""Print History page."""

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


class HistoryPage(QWidget):
    """Displays persistent SQLite print jobs with retry support."""

    refresh_requested = Signal()
    retry_requested = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        head = QHBoxLayout()
        col = QVBoxLayout()
        title = QLabel("Print History")
        title.setObjectName("PageTitle")
        sub = QLabel("Persistent SQLite print queue and independent retry")
        sub.setObjectName("PageSubtitle")
        col.addWidget(title)
        col.addWidget(sub)
        head.addLayout(col, 1)

        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self.refresh_requested.emit)
        self.retry_btn = QPushButton("Retry Selected")
        self.retry_btn.setObjectName("PrimaryBtn")
        self.retry_btn.clicked.connect(self._on_retry)
        head.addWidget(refresh_btn)
        head.addWidget(self.retry_btn)
        root.addLayout(head)

        card = QFrame()
        card.setObjectName("Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 12, 14, 12)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["Job ID", "Receipt", "Source", "Status", "Attempts", "Error"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(self.table)
        root.addWidget(card, 1)

    def _on_retry(self) -> None:
        row = self.table.currentRow()
        if row >= 0:
            item = self.table.item(row, 0)
            if item:
                self.retry_requested.emit(item.text())

    def update_jobs(self, jobs: list[dict]) -> None:
        self.table.setRowCount(len(jobs))
        for i, job in enumerate(jobs):
            self.table.setItem(i, 0, QTableWidgetItem(job.get("job_id", "")))
            self.table.setItem(i, 1, QTableWidgetItem(job.get("receipt_no", "")))
            self.table.setItem(i, 2, QTableWidgetItem(job.get("source", "")))
            self.table.setItem(i, 3, QTableWidgetItem(job.get("status", "").upper()))
            self.table.setItem(i, 4, QTableWidgetItem(str(job.get("attempts", 0))))
            self.table.setItem(i, 5, QTableWidgetItem(job.get("error_message") or ""))
