"""Entry point for Shakoria Print Bridge Desktop Edition GUI & System Tray."""

from __future__ import annotations

import argparse
import os
import sys

from PySide6.QtCore import QTimer
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QSystemTrayIcon

from desktop.api_client import BridgeApiClient
from desktop.main_window import MainWindow
from desktop.supervisor import BackendSupervisor
from desktop.theme import APP_QSS
from desktop.tray import BridgeTrayIcon, create_brand_icon


SINGLE_INSTANCE_KEY = "ShakoriaPrintBridgeSingleInstance"


def _notify_existing_instance() -> bool:
    sock = QLocalSocket()
    sock.connectToServer(SINGLE_INSTANCE_KEY)
    if sock.waitForConnected(250):
        sock.write(b"SHOW")
        sock.flush()
        sock.waitForBytesWritten(250)
        sock.disconnectFromServer()
        return True
    return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Shakoria Print Bridge Desktop Edition")
    parser.add_argument("--minimized", action="store_true", help="Start quietly in the Windows system tray")
    parser.add_argument("--cwd", default=None, help="Optional working directory")
    args, qt_args = parser.parse_known_args(argv)

    if args.cwd and os.path.isdir(args.cwd):
        os.chdir(args.cwd)

    app = QApplication([sys.argv[0], *qt_args])
    app.setApplicationName("Shakoria Print Bridge")
    app.setWindowIcon(create_brand_icon())
    app.setStyleSheet(APP_QSS)

    if _notify_existing_instance():
        return 0

    tray_available = QSystemTrayIcon.isSystemTrayAvailable()
    app.setQuitOnLastWindowClosed(not tray_available)

    supervisor = BackendSupervisor()
    supervisor.start(wait_ready_seconds=8.0)

    client = BridgeApiClient()
    win = MainWindow(client=client, supervisor=supervisor, minimize_to_tray=tray_available)

    QLocalServer.removeServer(SINGLE_INSTANCE_KEY)
    ipc_server = QLocalServer(win)
    if ipc_server.listen(SINGLE_INSTANCE_KEY):
        def _on_ipc_conn() -> None:
            conn = ipc_server.nextPendingConnection()
            if conn:
                conn.close()
            win.show_and_focus(0)
        ipc_server.newConnection.connect(_on_ipc_conn)

    tray: BridgeTrayIcon | None = None
    if tray_available:
        tray = BridgeTrayIcon()
        tray.open_dashboard_requested.connect(lambda: win.show_and_focus(0))
        tray.test_print_requested.connect(win.run_test_print)
        tray.mobile_pairing_requested.connect(lambda: (win.show_and_focus(0), win.generate_pairing_qr()))
        tray.settings_requested.connect(lambda: win.show_and_focus(1))
        tray.check_updates_requested.connect(lambda: (win.show_and_focus(5), win.check_for_updates()))
        tray.restart_service_requested.connect(win.restart_service)

        def _exit_all() -> None:
            win._force_quit = True
            tray.hide()
            supervisor.stop()
            app.quit()

        tray.exit_requested.connect(_exit_all)
        tray.show()

    # Periodic backend crash-recovery watchdog
    watchdog = QTimer(win)
    watchdog.setInterval(10000)
    watchdog.timeout.connect(supervisor.check_and_recover)
    watchdog.start()

    # Periodic background update check (continues even when dashboard is hidden in tray)
    if supervisor.settings.auto_update_enabled:
        update_timer = QTimer(win)
        interval_ms = max(1, int(supervisor.settings.update_check_interval_hours)) * 3600 * 1000
        update_timer.setInterval(interval_ms)
        update_timer.timeout.connect(win.check_for_updates)
        update_timer.start()
        QTimer.singleShot(30000, win.check_for_updates)

    if not args.minimized or not tray_available:
        win.show()

    exit_code = app.exec()
    supervisor.stop()
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
