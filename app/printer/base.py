"""Modular printer-driver interface for Shakoria Print Bridge."""

from __future__ import annotations

from abc import ABC, abstractmethod

from PIL import Image

from app.models import PrinterInfo


class PrinterError(RuntimeError):
    """Raised when a printer is unavailable or fails to accept a print job."""


class PrinterDriver(ABC):
    """Abstract interface for Windows and mock receipt printer drivers."""

    mode: str = "base"

    @abstractmethod
    def list_printers(self, default_printer: str = "") -> list[PrinterInfo]:
        """Return available printers visible to this driver."""

    @abstractmethod
    def check_printer(self, printer_name: str) -> tuple[bool, str]:
        """Return (is_ready, human_readable_detail) for the target printer."""

    @abstractmethod
    def print_image(
        self,
        printer_name: str,
        image_1bit: Image.Image,
        job_title: str = "Shakoria Receipt",
        copies: int = 1,
        auto_cut: bool = True,
        feed_lines: int = 4,
    ) -> None:
        """Send a prepared 1-bit monochrome receipt image to the printer."""
