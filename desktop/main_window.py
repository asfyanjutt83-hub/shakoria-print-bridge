"""Main PySide6 window for Shakoria Print Bridge Desktop Edition."""

from __future__ import annotations

from PySide6.QtCore import QThread, QTimer, Signal
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.updater.checker import UpdateChecker
from desktop.api_client import BridgeApiClient
from desktop.pages.about_page import AboutPage
from desktop.pages.dashboard_page import DashboardPage
from desktop.pages.devices_page import DevicesPage
from desktop.pages.history_page import HistoryPage
from desktop.pages.network_page import NetworkPage
from desktop.pages.printers_page import PrintersPage
from desktop.pages.updates_page import UpdatesPage
from desktop.supervisor import BackendSupervisor
from desktop.tray import create_brand_icon


class _RefreshWorker(QThread):
    """Background worker to poll bridge health, printers, and jobs without blocking UI."""

    finished_data = Signal(dict)

    def __init__(self, client: BridgeApiClient) -> None:
        super().__init__()
        self.client = client

    def run(self) -> None:
        result: dict = {"health": None, "printers": [], "jobs": [], "devices": [], "error": ""}
        try:
            result["health"] = self.client.get_health()
            result["printers"] = self.client.get_printers().get("printers", [])
            result["jobs"] = self.client.get_jobs(limit=50).get("jobs", [])
            result["devices"] = self.client.get_devices()
        except Exception as exc:
            result["error"] = str(exc)
        self.finished_data.emit(result)


class _UpdateWorker(QThread):
    """Background worker that checks for signed updates without blocking UI or printing."""

    finished_check = Signal(object)

    def __init__(self, repo: str, channel: str, download: bool = True) -> None:
        super().__init__()
        self.repo = repo
        self.channel = channel
        self.download = download

    def run(self) -> None:
        checker = UpdateChecker(repo=self.repo, channel=self.channel)
        res = checker.check_and_download(download=self.download)
        self.finished_check.emit(res)


class MainWindow(QMainWindow):
    """Shakoria Print Bridge Desktop Edition main dashboard window."""

    def __init__(
        self,
        client: BridgeApiClient | None = None,
        supervisor: BackendSupervisor | None = None,
        auto_refresh: bool = True,
        minimize_to_tray: bool = True,
    ) -> None:
        super().__init__()
        self.client = client or BridgeApiClient()
        self.supervisor = supervisor
        self.minimize_to_tray = minimize_to_tray
        self._force_quit = False
        self._last_lan_ip: str | None = None
        self._active_pair_code: tuple[str, str] | None = None
        self._worker: _RefreshWorker | None = None
        self._update_worker: _UpdateWorker | None = None

        self.setWindowTitle("Shakoria Print Bridge")
        self.setWindowIcon(create_brand_icon())
        self.resize(1040, 680)
        self.setMinimumSize(880, 580)

        root = QWidget()
        root.setObjectName("CentralRoot")
        self.setCentralWidget(root)

        shell = QHBoxLayout(root)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)

        # Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(220)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(14, 18, 14, 16)
        side_layout.setSpacing(6)

        brand = QLabel("Shakoria Print Bridge")
        brand.setObjectName("SidebarBrand")
        brand.setWordWrap(True)
        sub = QLabel("Desktop Edition")
        sub.setObjectName("SidebarSub")
        side_layout.addWidget(brand)
        side_layout.addWidget(sub)
        side_layout.addSpacing(14)

        # Pages
        self.stack = QStackedWidget()
        self.dashboard_page = DashboardPage()
        self.printers_page = PrintersPage()
        self.devices_page = DevicesPage()
        self.history_page = HistoryPage()
        self.network_page = NetworkPage(self.client.settings)
        self.updates_page = UpdatesPage()
        self.about_page = AboutPage()

        pages = [
            ("Dashboard", self.dashboard_page),
            ("Printer Settings", self.printers_page),
            ("Mobile Devices", self.devices_page),
            ("Print History", self.history_page),
            ("Network Settings", self.network_page),
            ("Updates", self.updates_page),
            ("About", self.about_page),
        ]

        self.nav_buttons: list[QPushButton] = []
        for idx, (label, widget) in enumerate(pages):
            self.stack.addWidget(widget)
            btn = QPushButton(label)
            btn.setObjectName("NavButton")
            btn.clicked.connect(lambda _checked=False, i=idx: self.select_page(i))
            side_layout.addWidget(btn)
            self.nav_buttons.append(btn)

        side_layout.addStretch(1)
        shell.addWidget(sidebar)
        shell.addWidget(self.stack, 1)

        # Signals
        self.dashboard_page.refresh_requested.connect(self.refresh_now)
        self.dashboard_page.test_print_requested.connect(self.run_test_print)
        self.dashboard_page.pair_code_requested.connect(self.generate_pairing_qr)
        self.printers_page.refresh_requested.connect(self.refresh_now)
        self.printers_page.test_print_requested.connect(self.run_test_print)
        self.printers_page.save_settings_requested.connect(self.save_printer_settings)
        self.printers_page.sync_settings(self.client.settings.driver_mode, self.client.settings.paper_width_mm)
        self.devices_page.pair_code_requested.connect(self.generate_pairing_qr)
        self.devices_page.refresh_requested.connect(self.refresh_now)
        self.devices_page.rename_requested.connect(self.rename_device)
        self.devices_page.revoke_requested.connect(self.revoke_device)
        self.devices_page.reset_all_requested.connect(self.reset_all_devices)
        self.history_page.refresh_requested.connect(self.refresh_now)
        self.history_page.retry_requested.connect(self.retry_job)
        self.network_page.restart_service_requested.connect(self.restart_service)
        self.updates_page.check_updates_requested.connect(self.check_for_updates)

        self.select_page(0)

        self.timer = QTimer(self)
        self.timer.setInterval(5000)
        self.timer.timeout.connect(self.refresh_now)
        if auto_refresh:
            self.timer.start()
            QTimer.singleShot(150, self.refresh_now)

    def select_page(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        for idx, btn in enumerate(self.nav_buttons):
            btn.setProperty("active", "true" if idx == index else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def refresh_now(self) -> None:
        if self._worker and self._worker.isRunning():
            return
        self._worker = _RefreshWorker(self.client)
        self._worker.finished_data.connect(self._apply_refresh)
        self._worker.start()

    def _apply_refresh(self, data: dict) -> None:
        health = data.get("health")
        error = data.get("error", "")
        port = self.client.settings.port
        self.dashboard_page.update_health(health, port=port, error=error)
        if health:
            lan_ip = health.get("lan_ip", "127.0.0.1")
            self.network_page.update_lan_ip(
                lan_ip,
                port,
                iface=health.get("network_interface", ""),
                usable_ips=health.get("usable_ips", []),
            )
            if self._last_lan_ip and self._last_lan_ip != lan_ip and self._active_pair_code:
                code, expires_at = self._active_pair_code
                self.dashboard_page.show_pairing_qr(
                    lan_ip=lan_ip,
                    port=port,
                    code=code,
                    expires_at=expires_at,
                    pos_url=self.client.settings.pos_url,
                )
            self._last_lan_ip = lan_ip
        self.printers_page.update_printers(data.get("printers", []))
        jobs = data.get("jobs", [])
        self.dashboard_page.update_jobs(jobs)
        self.history_page.update_jobs(jobs)
        self.devices_page.update_devices(data.get("devices", []))

    def run_test_print(self) -> None:
        try:
            job = self.client.send_test_print()
            self.refresh_now()
            QMessageBox.information(
                self,
                "Test Print",
                f"Test receipt status: {job.get('status')} ({job.get('printer_name')})",
            )
        except Exception as exc:
            QMessageBox.warning(self, "Test Print Failed", str(exc))

    def generate_pairing_qr(self) -> None:
        try:
            health = self.client.get_health()
            minted = self.client.mint_pairing_code("Mobile POS")
            self._active_pair_code = (minted["pairing_code"], minted["expires_at"])
            self.dashboard_page.show_pairing_qr(
                lan_ip=health.get("lan_ip", "127.0.0.1"),
                port=self.client.settings.port,
                code=minted["pairing_code"],
                expires_at=minted["expires_at"],
                pos_url=self.client.settings.pos_url,
            )
            self.select_page(0)
        except Exception as exc:
            QMessageBox.warning(self, "Pairing Code Error", str(exc))

    def retry_job(self, job_id: str) -> None:
        try:
            job = self.client.retry_job(job_id)
            self.refresh_now()
            QMessageBox.information(self, "Retry Print", f"Job {job_id[:8]} status: {job.get('status')}")
        except Exception as exc:
            QMessageBox.warning(self, "Retry Failed", str(exc))

    def rename_device(self, device_id: str, current_name: str) -> None:
        new_name, ok = QInputDialog.getText(self, "Rename Device", "New device name:", text=current_name)
        if not ok or not new_name.strip():
            return
        try:
            self.client.rename_device(device_id, new_name.strip())
            self.refresh_now()
        except Exception as exc:
            QMessageBox.warning(self, "Rename Failed", str(exc))

    def revoke_device(self, device_id: str, name: str) -> None:
        ans = QMessageBox.question(self, "Revoke Device", f"Revoke printing access for '{name}'?")
        if ans != QMessageBox.StandardButton.Yes:
            return
        try:
            self.client.revoke_device(device_id)
            self.refresh_now()
        except Exception as exc:
            QMessageBox.warning(self, "Revoke Failed", str(exc))

    def reset_all_devices(self) -> None:
        ans = QMessageBox.warning(
            self,
            "Security Reset",
            "Revoke ALL paired devices? Every mobile and desktop browser will need to pair again.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if ans != QMessageBox.StandardButton.Yes:
            return
        try:
            self.client.reset_all_devices()
            self.refresh_now()
        except Exception as exc:
            QMessageBox.warning(self, "Security Reset Failed", str(exc))

    def restart_service(self) -> None:
        if not self.supervisor:
            QMessageBox.information(self, "Restart Service", "No local backend supervisor attached.")
            return
        ok = self.supervisor.restart()
        self.refresh_now()
        if ok:
            QMessageBox.information(self, "Print Service", "Print Bridge backend restarted successfully.")
        else:
            QMessageBox.warning(self, "Print Service", "Print Bridge backend failed to restart.")

    def save_printer_settings(self, printer_name: str, driver_mode: str, paper_mm: int) -> None:
        from app.config import save_settings

        settings = self.client.settings
        if printer_name:
            settings.default_printer = printer_name
        settings.driver_mode = driver_mode  # type: ignore[assignment]
        settings.paper_width_mm = paper_mm
        settings.printable_width_px = 384 if paper_mm <= 60 else 576
        save_settings(settings)
        if self.supervisor:
            self.supervisor.settings = settings
            self.supervisor.restart()
        self.refresh_now()
        QMessageBox.information(
            self,
            "Printer Settings Saved",
            f"Default Printer: {settings.default_printer}\nMode: {driver_mode.upper()} · Paper: {paper_mm}mm",
        )

    def show_and_focus(self, page_index: int | None = None) -> None:
        if page_index is not None:
            self.select_page(page_index)
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event: QCloseEvent) -> None:
        if self.minimize_to_tray and not self._force_quit:
            event.ignore()
            self.hide()
            return
        super().closeEvent(event)

    def check_for_updates(self) -> None:
        if self._update_worker and self._update_worker.isRunning():
            return
        self.updates_page.set_status("Checking for verified updates...")
        channel = self.updates_page.channel_combo.currentText()
        self._update_worker = _UpdateWorker(
            repo=self.client.settings.update_repo,
            channel=channel,
            download=self.updates_page.auto_check.isChecked(),
        )
        self._update_worker.finished_check.connect(self._on_update_checked)
        self._update_worker.start()

    def _on_update_checked(self, res) -> None:
        self.updates_page.set_status(res.message)
        if res.status == "available":
            self.dashboard_page.card_version.set_status(
                f"v{res.latest_version} ready",
                "Verified update downloaded",
                "ok",
            )
            if self.updates_page.auto_check.isChecked() and res.zip_path and res.manifest:
                self._launch_updater_process(res.zip_path, res.manifest.sha256)

    def _launch_updater_process(self, zip_path, sha256: str) -> None:
        import shutil
        import subprocess
        import sys
        from pathlib import Path

        from app.paths import get_app_data_dir

        if getattr(sys, "frozen", False):
            install_dir = Path(sys.executable).parent
            updater_src = install_dir / "ShakoriaUpdater.exe"
            if not updater_src.exists():
                return
            stage_dir = get_app_data_dir() / "updater_bin"
            stage_dir.mkdir(parents=True, exist_ok=True)
            updater_exe = stage_dir / "ShakoriaUpdater.exe"
            shutil.copy2(updater_src, updater_exe)
            cmd = [
                str(updater_exe),
                "--install-dir",
                str(install_dir),
                "--zip",
                str(zip_path),
                "--sha256",
                sha256,
                "--port",
                str(self.client.settings.port),
            ]
        else:
            return
        subprocess.Popen(cmd, creationflags=0x08000000)
