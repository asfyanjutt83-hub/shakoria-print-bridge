"""Receipt image decoding, 80mm scaling, and ESC/POS raster conversion."""

from __future__ import annotations

import base64
import hashlib
import io

from PIL import Image, ImageOps


MAX_RASTER_CHUNK_HEIGHT = 1024


def decode_receipt_image(image_base64: str) -> tuple[Image.Image, str]:
    """Decode base64 PNG/JPEG (with or without data URL prefix) and return (Image, sha256)."""
    payload = image_base64.strip()
    if "," in payload and payload.lower().startswith("data:image"):
        payload = payload.split(",", 1)[1]

    try:
        raw_bytes = base64.b64decode(payload, validate=True)
    except Exception as exc:
        raise ValueError(f"Invalid base64 image payload: {exc}") from exc

    sha256 = hashlib.sha256(raw_bytes).hexdigest()

    try:
        img = Image.open(io.BytesIO(raw_bytes))
        img.load()
    except Exception as exc:
        raise ValueError(f"Unable to decode receipt image: {exc}") from exc

    # Composite transparent PNGs onto pure white
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        white_bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        img = Image.alpha_composite(white_bg, rgba).convert("RGB")
    elif img.mode != "RGB":
        img = img.convert("RGB")

    return img, sha256


def prepare_monochrome_receipt(
    img: Image.Image,
    target_width_px: int = 576,
    threshold: int = 185,
) -> Image.Image:
    """Scale receipt proportionally to 80mm print width (576px @ 203 DPI) and binarize.

    Uses LANCZOS resampling when resizing is needed and a thermal-tuned threshold (185)
    so anti-aliased Urdu/English strokes remain solid black without muddying QR modules.
    """
    if img.width != target_width_px:
        ratio = target_width_px / float(img.width)
        target_height = max(1, int(round(img.height * ratio)))
        img = img.resize((target_width_px, target_height), Image.Resampling.LANCZOS)

    gray = ImageOps.grayscale(img)
    # Sharp threshold keeps Urdu Nastaleeq text and QR modules crisp without dithering noise
    bw = gray.point(lambda px: 0 if px < threshold else 255, mode="1")
    return bw


def image_to_escpos_raster(
    img_1bit: Image.Image,
    feed_lines: int = 4,
    auto_cut: bool = True,
) -> bytes:
    """Convert a 1-bit Pillow image into ESC/POS GS v 0 raster command bytes."""
    if img_1bit.mode != "1":
        img_1bit = img_1bit.convert("1")

    width, height = img_1bit.size
    # GS v 0 expects width in bytes (padded to multiple of 8 pixels)
    width_bytes = (width + 7) // 8
    padded_width = width_bytes * 8

    if padded_width != width:
        canvas = Image.new("1", (padded_width, height), 1)  # 1 = white
        canvas.paste(img_1bit, (0, 0))
        img_1bit = canvas

    # In Pillow mode "1", 0 = black and 255 = white. Invert so 1 = black dot for ESC/POS.
    inverted = ImageOps.invert(img_1bit.convert("L")).convert("1")
    raw_bits = inverted.tobytes()

    chunks: list[bytes] = [b"\x1b@"]  # ESC @ Initialize printer

    for y_start in range(0, height, MAX_RASTER_CHUNK_HEIGHT):
        chunk_h = min(MAX_RASTER_CHUNK_HEIGHT, height - y_start)
        x_l = width_bytes & 0xFF
        x_h = (width_bytes >> 8) & 0xFF
        y_l = chunk_h & 0xFF
        y_h = (chunk_h >> 8) & 0xFF

        header = bytes([0x1D, 0x76, 0x30, 0x00, x_l, x_h, y_l, y_h])
        start_idx = y_start * width_bytes
        end_idx = (y_start + chunk_h) * width_bytes
        chunks.append(header + raw_bits[start_idx:end_idx])

    if feed_lines > 0:
        chunks.append(bytes([0x1B, 0x64, min(255, feed_lines)]))  # ESC d n

    if auto_cut:
        chunks.append(b"\x1dV\x42\x00")  # GS V 66 0 (feed and partial cut)

    return b"".join(chunks)
