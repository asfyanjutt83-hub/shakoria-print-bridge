"""Runtime configuration for Shakoria Print Bridge."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from config.json and environment variables."""

    model_config = SettingsConfigDict(
        env_prefix="SHAKORIA_BRIDGE_",
        env_file=".env",
        extra="ignore",
    )

    host: str = "0.0.0.0"
    port: int = 9100
    default_printer: str = "POS80 Printer"
    driver_mode: Literal["raw", "gdi", "mock"] = "raw"
    paper_width_mm: int = 80
    printer_dpi: int = 203
    printable_width_px: int = 576
    allowed_origins: list[str] = Field(
        default_factory=lambda: [
            "https://honey-pos.asfyanjutt63.workers.dev",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
    )
    pos_url: str = "https://honey-pos.asfyanjutt63.workers.dev"
    db_path: str = "data/print_bridge.db"
    pairing_code_ttl_seconds: int = 300
    auto_cut: bool = True
    feed_lines_after_print: int = 4
    mock_output_dir: str = "data/mock_prints"


def load_settings(config_path: str | Path | None = None) -> Settings:
    """Load settings from JSON config file (if present) overlaid with env vars."""
    path = Path(config_path or os.environ.get("BRIDGE_CONFIG", "config.json"))
    if path.exists():
        raw = json.loads(path.read_text(encoding="utf-8"))
        return Settings(**raw)
    return Settings()
