"""Reusable KPI/status card widget."""

from __future__ import annotations

from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout


ACCENT_COLORS = {
    "ok": "#14432F",
    "warn": "#B7791F",
    "error": "#B91C1C",
    "neutral": "#1A241E",
}


class StatusCard(QFrame):
    """Card displaying a metric title, primary value, and muted subtitle."""

    def __init__(self, title: str, value: str = "—", subtitle: str = "") -> None:
        super().__init__()
        self.setObjectName("Card")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(4)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("MutedText")

        self.value_label = QLabel(value)
        self.value_label.setStyleSheet("font-size: 16px; font-weight: 700;")
        self.value_label.setWordWrap(True)

        self.sub_label = QLabel(subtitle)
        self.sub_label.setObjectName("MutedText")
        self.sub_label.setWordWrap(True)

        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)
        layout.addWidget(self.sub_label)
        layout.addStretch(1)

    def set_status(self, value: str, subtitle: str = "", level: str = "neutral") -> None:
        color = ACCENT_COLORS.get(level, ACCENT_COLORS["neutral"])
        self.value_label.setText(value)
        self.value_label.setStyleSheet(f"font-size: 16px; font-weight: 700; color: {color};")
        self.sub_label.setText(subtitle)
