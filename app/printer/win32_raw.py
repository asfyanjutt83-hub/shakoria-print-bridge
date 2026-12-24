"""Windows Spooler RAW ESC/POS driver via pywin32 (win32print)."""

from __future__ import annotations

from PIL import Image

from app.imaging import image_to_escpos_raster
from app.models import PrinterInfo
from app.printer.base import PrinterDriver, PrinterError

try:
    import win32print
except ImportError:  # pragma: no cover - non-Windows fallback
    win32print = None


def _decode_status(status_code: int) -> str:
    if status_code == 0:
        return "ready"
    flags = []
    if win32print:
        mapping = [
            (win32print.PRINTER_STATUS_PAUSED, "paused"),
            (win32print.PRINTER_STATUS_ERROR, "error"),
            (win32print.PRINTER_STATUS_OFFLINE, "offline"),
            (win32print.PRINTER_STATUS_PAPER_OUT, "paper_out"),
            (win32print.PRINTER_STATUS_PAPER_JAM, "paper_jam"),
            (win32print.PRINTER_STATUS_PRINTING, "printing"),
            (win32print.PRINTER_STATUS_DOOR_OPEN, "door_open"),
        ]
        for bit, label in mapping:
            if status_code & bit:
                flags.append(label)
    return ",".join(flags) if flags else f"status_{status_code}"


def enumerate_windows_printers(default_printer: str = "") -> list[PrinterInfo]:
    """Enumerate local and network-connected Windows printers via win32print."""
    if win32print is None:
        return []

    flags = win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
    raw_printers = win32print.EnumPrinters(flags, None, 2)
    result: list[PrinterInfo] = []
    for p in raw_printers:
        name = p.get("pPrinterName", "")
        result.append(
            PrinterInfo(
                name=name,
                driver_name=p.get("pDriverName", "") or "",
                port_name=p.get("pPortName", "") or "",
                status=_decode_status(int(p.get("Status", 0))),
                is_default=(name.lower() == default_printer.lower()),
            )
        )
    return result


class Win32RawEscPosDriver(PrinterDriver):
    """Sends ESC/POS GS v 0 raster bytes directly to Windows Spooler in RAW mode."""

    mode = "raw"

    def list_printers(self, default_printer: str = "") -> list[PrinterInfo]:
        return enumerate_windows_printers(default_printer)

    def check_printer(self, printer_name: str) -> tuple[bool, str]:
        if win32print is None:
            return False, "pywin32 (win32print) is not available on this OS."
        try:
            handle = win32print.OpenPrinter(printer_name)
        except Exception as exc:
            return False, f"Cannot open printer '{printer_name}': {exc}"
        try:
            info = win32print.GetPrinter(handle, 2)
            status_str = _decode_status(int(info.get("Status", 0)))
            driver_name = info.get("pDriverName", "")
            port_name = info.get("pPortName", "")
            ready = "offline" not in status_str and "error" not in status_str
            return ready, f"{status_str} (driver={driver_name}, port={port_name})"
        except Exception as exc:
            return False, f"Failed to query printer '{printer_name}': {exc}"
        finally:
            win32print.ClosePrinter(handle)

    def print_image(
        self,
        printer_name: str,
        image_1bit: Image.Image,
        job_title: str = "Shakoria Receipt",
        copies: int = 1,
        auto_cut: bool = True,
        feed_lines: int = 4,
    ) -> None:
        if win32print is None:
            raise PrinterError("win32print is not available.")

        escpos_bytes = image_to_escpos_raster(
            image_1bit,
            feed_lines=feed_lines,
            auto_cut=auto_cut,
        )

        try:
            handle = win32print.OpenPrinter(printer_name)
        except Exception as exc:
            raise PrinterError(f"Failed to open printer '{printer_name}': {exc}") from exc

        try:
            for copy_idx in range(max(1, copies)):
                title = f"{job_title} ({copy_idx + 1}/{copies})" if copies > 1 else job_title
                win32print.StartDocPrinter(handle, 1, (title, None, "RAW"))
                try:
                    win32print.StartPagePrinter(handle)
                    win32print.WritePrinter(handle, escpos_bytes)
                    win32print.EndPagePrinter(handle)
                finally:
                    win32print.EndDocPrinter(handle)
        except Exception as exc:
            raise PrinterError(f"RAW print failed on '{printer_name}': {exc}") from exc
        finally:
            win32print.ClosePrinter(handle)
