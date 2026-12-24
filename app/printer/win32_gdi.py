"""Windows GDI driver via pywin32 (win32ui) + Pillow ImageWin."""

from __future__ import annotations

from PIL import Image

from app.models import PrinterInfo
from app.printer.base import PrinterDriver, PrinterError
from app.printer.win32_raw import enumerate_windows_printers

try:
    import win32print
    import win32ui
    from PIL import ImageWin
except ImportError:  # pragma: no cover - non-Windows fallback
    win32print = None
    win32ui = None
    ImageWin = None


class Win32GdiDriver(PrinterDriver):
    """Renders receipt image onto a Windows Printer DC using GDI StretchDIBits."""

    mode = "gdi"

    def list_printers(self, default_printer: str = "") -> list[PrinterInfo]:
        return enumerate_windows_printers(default_printer)

    def check_printer(self, printer_name: str) -> tuple[bool, str]:
        if win32print is None or win32ui is None:
            return False, "pywin32 (win32ui) is not available."
        printers = {p.name.lower(): p for p in self.list_printers(printer_name)}
        match = printers.get(printer_name.lower())
        if not match:
            return False, f"Printer '{printer_name}' not found."
        ready = "offline" not in match.status and "error" not in match.status
        return ready, f"{match.status} (driver={match.driver_name}, port={match.port_name})"

    def print_image(
        self,
        printer_name: str,
        image_1bit: Image.Image,
        job_title: str = "Shakoria Receipt",
        copies: int = 1,
        auto_cut: bool = True,
        feed_lines: int = 4,
    ) -> None:
        if win32ui is None or ImageWin is None:
            raise PrinterError("win32ui / ImageWin is not available.")

        rgb_img = image_1bit.convert("RGB")
        dib = ImageWin.Dib(rgb_img)

        for copy_idx in range(max(1, copies)):
            dc = win32ui.CreateDC()
            try:
                dc.CreatePrinterDC(printer_name)
                printable_w = dc.GetDeviceCaps(8)  # HORZRES
                target_w = min(printable_w, rgb_img.width) if printable_w > 0 else rgb_img.width
                scale = target_w / float(rgb_img.width)
                target_h = max(1, int(round(rgb_img.height * scale)))

                title = f"{job_title} ({copy_idx + 1}/{copies})" if copies > 1 else job_title
                dc.StartDoc(title)
                dc.StartPage()
                dib.draw(dc.GetHandleOutput(), (0, 0, target_w, target_h))
                dc.EndPage()
                dc.EndDoc()
            except Exception as exc:
                raise PrinterError(f"GDI print failed on '{printer_name}': {exc}") from exc
            finally:
                dc.DeleteDC()
