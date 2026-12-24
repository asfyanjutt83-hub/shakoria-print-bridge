"""Offscreen smoke tests for Shakoria Print Bridge PySide6 Desktop GUI."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from desktop.api_client import BridgeApiClient
from desktop.main_window import MainWindow
from desktop.theme import APP_QSS


def test_desktop_main_window_all_pages(tmp_path):
    app = QApplication.instance() or QApplication([])
    app.setStyleSheet(APP_QSS)

    client = BridgeApiClient(base_url="http://127.0.0.1:9100", token_path=tmp_path / "client.json")
    win = MainWindow(client=client, auto_refresh=False)

    assert win.stack.count() == 7
    for idx in range(7):
        win.select_page(idx)
        assert win.stack.currentIndex() == idx

    # Verify QR rendering and health update without network calls
    win.dashboard_page.update_health(
        {
            "status": "ok",
            "version": "1.0.0",
            "driver_mode": "raw",
            "default_printer": "POS80 Printer",
            "printer_ready": True,
            "printer_detail": "ready (driver=POS80ENG, port=USB001)",
            "queued_jobs": 0,
            "lan_ip": "192.168.2.5",
        },
        port=9100,
    )
    win.dashboard_page.show_pairing_qr("192.168.2.5", 9100, "123456", "2026-12-25T00:00:00")
    assert not win.dashboard_page.qr_widget.image_label.pixmap().isNull()

    # Verify minimize-to-tray on closeEvent
    win.show()
    win.close()
    assert not win.isVisible()

    win._force_quit = True
    win.close()


def test_tray_supervisor_and_startup_helpers():
    from desktop.startup import build_startup_command
    from desktop.supervisor import BackendSupervisor
    from desktop.tray import BridgeTrayIcon

    app = QApplication.instance() or QApplication([])
    tray = BridgeTrayIcon()
    assert tray.contextMenu() is not None
    assert len(tray.contextMenu().actions()) >= 7

    cmd = build_startup_command()
    assert "--minimized" in cmd

    sup = BackendSupervisor()
    built = sup._build_command()
    assert "uvicorn" in built and "app.main:app" in built
    _ = app
