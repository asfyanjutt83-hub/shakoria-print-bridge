"""Generate multi-resolution Windows .ico for Shakoria Print Bridge."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def build_icon(output_path: str | Path = "packaging/shakoria.ico") -> Path:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Rounded forest-green badge with gold border
    draw.rounded_rectangle(
        [8, 8, size - 8, size - 8],
        radius=52,
        fill=(20, 67, 47, 255),
        outline=(200, 155, 60, 255),
        width=12,
    )

    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 148)
    except OSError:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), "S", font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (size - tw) // 2 - bbox[0]
    ty = (size - th) // 2 - bbox[1]
    draw.text((tx, ty), "S", fill=(246, 235, 210, 255), font=font)

    img.save(
        out,
        format="ICO",
        sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    return out


if __name__ == "__main__":
    path = build_icon()
    print(f"Generated icon: {path}")
