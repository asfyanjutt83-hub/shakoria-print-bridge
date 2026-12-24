"""Printer driver factory."""

from __future__ import annotations

from app.config import Settings
from app.printer.base import PrinterDriver
from app.printer.mock import MockPrinterDriver
from app.printer.win32_gdi import Win32GdiDriver
from app.printer.win32_raw import Win32RawEscPosDriver


def get_driver(driver_mode: str, settings: Settings) -> PrinterDriver:
    """Return an instantiated PrinterDriver for the requested mode."""
    mode = (driver_mode or settings.driver_mode).lower()
    if mode == "raw":
        return Win32RawEscPosDriver()
    if mode == "gdi":
        return Win32GdiDriver()
    if mode == "mock":
        return MockPrinterDriver(settings.mock_output_dir)
    raise ValueError(f"Unsupported driver_mode: {driver_mode}")
