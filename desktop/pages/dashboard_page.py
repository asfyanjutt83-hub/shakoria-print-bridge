"""Main Dashboard page for Shakoria Print Bridge."""

from __future__ import annotations

import json

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app import __version__
from desktop.widgets.qr_widget import QrCodeWidget
from desktop.widgets.status_card import StatusCard


class DashboardPage(QWidget):
    """Overview of bridge status, printer, LAN IP, pairing QR, and recent jobs."""

    test_print_requested = Signal()
    refresh_requested = Signal()
    pair_code_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        # Header
        head = QHBoxLayout()
        title_col = QVBoxLayout()
        title = QLabel("Dashboard")
        title.setObjectName("PageTitle")
        sub = QLabel("Live printing bridge status, network address, mobile pairing & recent receipts")
        sub.setObjectName("PageSubtitle")
        title_col.addWidget(title)
        title_col.addWidget(sub)
        head.addLayout(title_col, 1)

        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.refresh_requested.emit)
        self.test_print_btn = QPushButton("Test Print")
        self.test_print_btn.setObjectName("PrimaryBtn")
        self.test_print_btn.clicked.connect(self.test_print_requested.emit)
        head.addWidget(self.refresh_btn)
        head.addWidget(self.test_print_btn)
        root.addLayout(head)

        # KPI Grid
        grid = QGridLayout()
        grid.setSpacing(10)
        self.card_service = StatusCard("Application Status", "Checking...", "Port 9100")
        self.card_printer = StatusCard("Printer", "—", "Checking Windows spooler")
        self.card_network = StatusCard("Shop LAN IPv4", "—", "Auto-detected interface")
        self.card_version = StatusCard("Version & Updates", f"v{__version__}", "Up to date (Phase 1)")
        grid.addWidget(self.card_service, 0, 0)
        grid.addWidget(self.card_printer, 0, 1)
        grid.addWidget(self.card_network, 0, 2)
        grid.addWidget(self.card_version, 0, 3)
        root.addLayout(grid)

        # Middle row: Recent jobs + Mobile Pairing QR
        mid = QHBoxLayout()
        mid.setSpacing(12)

        jobs_card = QFrame()
        jobs_card.setObjectName("Card")
        jobs_layout = QVBoxLayout(jobs_card)
        jobs_layout.setContentsMargins(14, 12, 14, 12)
        jobs_title = QLabel("Recent Print Jobs")
        jobs_title.setObjectName("SectionTitle")
        jobs_layout.addWidget(jobs_title)

        self.jobs_table = QTableWidget(0, 4)
        self.jobs_table.setHorizontalHeaderLabels(["Receipt", "Printer", "Status", "Time"])
        self.jobs_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.jobs_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.jobs_table.verticalHeader().setVisible(False)
        jobs_layout.addWidget(self.jobs_table)
        mid.addWidget(jobs_card, 3)

        qr_card = QFrame()
        qr_card.setObjectName("Card")
        qr_layout = QVBoxLayout(qr_card)
        qr_layout.setContentsMargins(14, 12, 14, 12)
        qr_layout.setSpacing(8)
        qr_title = QLabel("Mobile Pairing QR")
        qr_title.setObjectName("SectionTitle")
        self.qr_widget = QrCodeWidget(168)
        self.qr_info = QLabel("Click below to mint a one-time pairing code.")
        self.qr_info.setObjectName("MutedText")
        self.qr_info.setWordWrap(True)
        self.pair_btn = QPushButton("Generate Pairing QR")
        self.pair_btn.setObjectName("GoldBtn")
        self.pair_btn.clicked.connect(self.pair_code_requested.emit)
        qr_layout.addWidget(qr_title)
        qr_layout.addWidget(self.qr_widget)
        qr_layout.addWidget(self.qr_info)
        qr_layout.addWidget(self.pair_btn)
        qr_layout.addStretch(1)
        mid.addWidget(qr_card, 2)

        root.addLayout(mid, 1)

    def update_health(self, health: dict | None, port: int = 9100, error: str = "") -> None:
        if error or not health:
            self.card_service.set_status("Offline", error or f"Port {port} unreachable", "error")
            self.card_printer.set_status("Unknown", "Start backend to inspect printer", "warn")
            return

        ready = bool(health.get("printer_ready"))
        self.card_service.set_status("Running", f"API Port {port} · {health.get('driver_mode', 'raw').upper()} mode", "ok")
        self.card_printer.set_status(
            health.get("default_printer", "—"),
            health.get("printer_detail", ""),
            "ok" if ready else "warn",
        )
        lan_ip = health.get("lan_ip", "127.0.0.1")
        iface = health.get("network_interface", "")
        usable = health.get("usable_ips", [])
        extra = f" (+{len(usable) - 1} other)" if len(usable) > 1 else ""
        net_sub = f"{iface} · http://{lan_ip}:{port}{extra}" if iface else f"http://{lan_ip}:{port}"
        self.card_network.set_status(lan_ip, net_sub, "ok" if lan_ip != "127.0.0.1" else "warn")
        self.card_version.set_status(f"v{health.get('version', __version__)}", f"Queued jobs: {health.get('queued_jobs', 0)}", "neutral")

    def update_jobs(self, jobs: list[dict]) -> None:
        recent = jobs[:8]
        self.jobs_table.setRowCount(len(recent))
        for row_idx, job in enumerate(recent):
            self.jobs_table.setItem(row_idx, 0, QTableWidgetItem(job.get("receipt_no") or job["job_id"][:8]))
            self.jobs_table.setItem(row_idx, 1, QTableWidgetItem(job.get("printer_name", "")))
            self.jobs_table.setItem(row_idx, 2, QTableWidgetItem(job.get("status", "").upper()))
            self.jobs_table.setItem(row_idx, 3, QTableWidgetItem(job.get("created_at", "")[:19].replace("T", " ")))

    def show_pairing_qr(self, lan_ip: str, port: int, code: str, expires_at: str, pos_url: str = "") -> None:
        from urllib.parse import urlencode

        bridge_url = f"http://{lan_ip}:{port}"
        if pos_url:
            query = urlencode({"pair_url": bridge_url, "pair_code": code})
            payload = f"{pos_url.rstrip('/')}/?{query}"
        else:
            payload = json.dumps({"url": bridge_url, "code": code})
        self.qr_widget.set_payload(payload)
        self.qr_info.setText(f"LAN: {bridge_url}\nOne-time Code: {code}\nExpires: {expires_at[:19]} UTC")
