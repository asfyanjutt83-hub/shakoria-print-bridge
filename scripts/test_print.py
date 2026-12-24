"""CLI helper to test printer enumeration and send a sample 80mm receipt."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# Ensure project root is on sys.path when invoked as a script
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import load_settings
from app.imaging import prepare_monochrome_receipt
from app.printer import get_driver


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf"]
        if bold
        else ["C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf"]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def build_sample_receipt() -> Image.Image:
    """Create a crisp 576px-wide 80mm test receipt PNG."""
    img = Image.new("RGB", (576, 620), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    font_title = _load_font(34, bold=True)
    font_sub = _load_font(22, bold=True)
    font_body = _load_font(22, bold=False)
    font_total = _load_font(28, bold=True)

    draw.line([(16, 16), (560, 16)], fill=(0, 0, 0), width=4)
    draw.text((88, 34), "SHAKORIA DAWA KHANA", fill=(0, 0, 0), font=font_title)
    draw.text((124, 78), "Pure Golden Honey & Herbal", fill=(0, 0, 0), font=font_sub)
    draw.line([(16, 114), (560, 114)], fill=(0, 0, 0), width=4)

    draw.text((20, 132), "Receipt: SK-TEST01", fill=(0, 0, 0), font=font_sub)
    draw.text((20, 172), "Item                     Qty     Amount", fill=(0, 0, 0), font=font_sub)
    draw.line([(16, 204), (560, 204)], fill=(0, 0, 0), width=2)
    draw.text((20, 220), "Sidr Honey 500g          1 pc    Rs. 2,500", fill=(0, 0, 0), font=font_body)
    draw.text((20, 256), "Kalonji Oil 100ml        2 pc    Rs. 1,200", fill=(0, 0, 0), font=font_body)
    draw.line([(16, 302), (560, 302)], fill=(0, 0, 0), width=4)
    draw.text((20, 322), "TOTAL                            Rs. 3,700", fill=(0, 0, 0), font=font_total)
    draw.line([(16, 368), (560, 368)], fill=(0, 0, 0), width=4)

    draw.text((104, 396), "Shakoria Print Bridge 576px OK", fill=(0, 0, 0), font=font_sub)
    for y in range(446, 566, 12):
        for x in range(228, 348, 12):
            if ((x + y) // 12) % 2 == 0:
                draw.rectangle([x, y, x + 11, y + 11], fill=(0, 0, 0))

    return img


def main() -> None:
    parser = argparse.ArgumentParser(description="Test Shakoria Print Bridge printers.")
    parser.add_argument("--mode", choices=["mock", "raw", "gdi"], default="mock")
    parser.add_argument("--printer", default=None, help="Target Windows printer name")
    parser.add_argument("--list-only", action="store_true", help="Only list detected printers")
    args = parser.parse_args()

    settings = load_settings()
    driver = get_driver(args.mode, settings)
    target_printer = args.printer or settings.default_printer

    print(f"Driver mode: {args.mode}")
    print("Detected printers:")
    for p in driver.list_printers(target_printer):
        mark = "*" if p.is_default else " "
        print(f"  [{mark}] {p.name} | driver={p.driver_name} | port={p.port_name} | status={p.status}")

    if args.list_only:
        return

    ready, detail = driver.check_printer(target_printer)
    print(f"Target printer '{target_printer}': ready={ready} ({detail})")

    mono = prepare_monochrome_receipt(build_sample_receipt(), target_width_px=settings.printable_width_px)
    driver.print_image(
        printer_name=target_printer,
        image_1bit=mono,
        job_title="Shakoria Phase 1 Test",
        copies=1,
        auto_cut=settings.auto_cut,
        feed_lines=settings.feed_lines_after_print,
    )
    print("Test print dispatched successfully.")


if __name__ == "__main__":
    main()
