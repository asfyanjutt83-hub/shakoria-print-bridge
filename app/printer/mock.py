"""Mock printer driver for automated tests and dry-run verification."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

from app.imaging import image_to_escpos_raster
from app.models import PrinterInfo
from app.printer.base import PrinterDriver


class MockPrinterDriver(PrinterDriver):
    """Writes processed 80mm PNG and ESC/POS raster bytes to disk instead of printing."""

    mode = "mock"

    def __init__(self, output_dir: str | Path = "data/mock_prints") -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.printed_files: list[Path] = []

    def list_printers(self, default_printer: str = "") -> list[PrinterInfo]:
        return [
            PrinterInfo(
                name="Mock Thermal 80mm",
                driver_name="MockDriver",
                port_name="FILE:",
                status="ready",
                is_default=True,
            )
        ]

    def check_printer(self, printer_name: str) -> tuple[bool, str]:
        return True, f"ready (mock output={self.output_dir})"

    def print_image(
        self,
        printer_name: str,
        image_1bit: Image.Image,
        job_title: str = "Shakoria Receipt",
        copies: int = 1,
        auto_cut: bool = True,
        feed_lines: int = 4,
    ) -> None:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
        safe_title = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in job_title)[:40]
        png_path = self.output_dir / f"{stamp}_{safe_title}.png"
        bin_path = self.output_dir / f"{stamp}_{safe_title}.escpos.bin"

        image_1bit.save(png_path, format="PNG")
        escpos_bytes = image_to_escpos_raster(image_1bit, feed_lines=feed_lines, auto_cut=auto_cut)
        bin_path.write_bytes(escpos_bytes)
        self.printed_files.append(png_path)
