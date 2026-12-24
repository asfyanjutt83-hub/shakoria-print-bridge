"""QR code preview widget using qrcode + Pillow + QPixmap."""

from __future__ import annotations

import io

import qrcode
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class QrCodeWidget(QWidget):
    """Renders a crisp monochrome QR code inside the desktop dashboard."""

    def __init__(self, size: int = 168) -> None:
        super().__init__()
        self._size = size
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.image_label = QLabel("Generate a pairing code\nto display QR")
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setFixedSize(size, size)
        self.image_label.setStyleSheet(
            "background: #FFFFFF; border: 1px solid #DFE4DF; border-radius: 8px; color: #5E6B63;"
        )
        layout.addWidget(self.image_label)

    def set_payload(self, data: str) -> None:
        if not data:
            self.image_label.setPixmap(QPixmap())
            self.image_label.setText("No QR payload")
            return
        qr = qrcode.QRCode(border=2, box_size=6)
        qr.add_data(data)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        pix = QPixmap()
        pix.loadFromData(buf.getvalue(), "PNG")
        self.image_label.setPixmap(
            pix.scaled(
                self._size - 12,
                self._size - 12,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.FastTransformation,
            )
        )
