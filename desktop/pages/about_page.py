"""About & Diagnostics page."""

from __future__ import annotations

import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app import __version__
from app.paths import get_app_data_dir, get_logs_dir


class AboutPage(QWidget):
    """Application metadata and sanitized diagnostic bundle export."""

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
        layout.setSpacing(8)
        layout.addWidget(QLabel(f"Product: Shakoria Print Bridge Desktop Edition v{__version__}"))
        layout.addWidget(QLabel("Backend: FastAPI + Uvicorn + SQLite WAL + Pillow + pywin32 ESC/POS"))
        layout.addWidget(QLabel("Desktop UI: PySide6"))
        layout.addWidget(QLabel(f"User Data Folder: {get_app_data_dir()}"))

        export_btn = QPushButton("Export Diagnostics (.zip)")
        export_btn.setObjectName("PrimaryBtn")
        export_btn.clicked.connect(self.export_diagnostics)
        layout.addWidget(export_btn)

        root.addWidget(card)
        root.addStretch(1)

    def export_diagnostics(self) -> None:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        default_name = str(Path.home() / f"shakoria_diagnostics_{stamp}.zip")
        out_path, _ = QFileDialog.getSaveFileName(self, "Save Diagnostics", default_name, "Zip Files (*.zip)")
        if not out_path:
            return
        try:
            with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                logs_dir = get_logs_dir()
                for log_file in logs_dir.glob("*.log*"):
                    zf.write(log_file, arcname=f"logs/{log_file.name}")
                cfg_file = get_app_data_dir() / "config.json"
                if cfg_file.exists():
                    zf.write(cfg_file, arcname="config.json")
                meta = {"version": __version__, "exported_at": stamp, "data_dir": str(get_app_data_dir())}
                zf.writestr("meta.json", json.dumps(meta, indent=2))
            QMessageBox.information(self, "Diagnostics Exported", f"Saved diagnostic bundle to:\n{out_path}")
        except Exception as exc:
            QMessageBox.warning(self, "Export Failed", str(exc))
