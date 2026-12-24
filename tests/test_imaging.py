"""Unit tests for receipt image decoding, scaling, and ESC/POS raster encoding."""

from __future__ import annotations

import base64
import io

from PIL import Image, ImageDraw

from app.imaging import (
    decode_receipt_image,
    image_to_escpos_raster,
    prepare_monochrome_receipt,
)


def _png_b64(width: int, height: int, mode: str = "RGBA", bg=(255, 255, 255, 0)) -> str:
    img = Image.new(mode, (width, height), bg)
    draw = ImageDraw.Draw(img)
    draw.rectangle([10, 10, width - 10, height - 10], outline=(0, 0, 0, 255) if mode == "RGBA" else 0, width=4)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def test_decode_handles_data_url_and_transparent_background():
    b64 = "data:image/png;base64," + _png_b64(816, 400, mode="RGBA", bg=(255, 255, 255, 0))
    img, sha256 = decode_receipt_image(b64)
    assert img.mode == "RGB"
    assert img.size == (816, 400)
    assert len(sha256) == 64
    # Transparent corner should composite onto pure white
    assert img.getpixel((0, 0)) == (255, 255, 255)


def test_prepare_monochrome_scales_to_576px_width():
    b64 = _png_b64(816, 1632, mode="RGB", bg=(255, 255, 255))
    img, _ = decode_receipt_image(b64)
    mono = prepare_monochrome_receipt(img, target_width_px=576)
    assert mono.mode == "1"
    assert mono.size == (576, 1152)


def test_escpos_raster_chunks_tall_receipt_with_cut():
    # 2500px tall -> should produce 3 GS v 0 chunks (1024, 1024, 452)
    img = Image.new("1", (576, 2500), 1)
    raw = image_to_escpos_raster(img, feed_lines=4, auto_cut=True)
    assert raw.startswith(b"\x1b@")
    assert raw.count(b"\x1dv0\x00") == 3
    assert raw.endswith(b"\x1b\x64\x04\x1dVB\x00")
