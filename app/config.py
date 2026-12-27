"""Runtime configuration for Shakoria Print Bridge."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.paths import get_app_data_dir, is_frozen


def default_db_path() -> str:
    return str(get_app_data_dir() / "print_bridge.db")


def default_mock_dir() -> str:
    return str(get_app_data_dir() / "mock_prints")


def default_config_path() -> Path:
    if is_frozen():
        return get_app_data_dir() / "config.json"
    return Path("config.json")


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
    update_repo: str = "asfyanjutt83-hub/shakoria-print-bridge"
    update_channel: Literal["stable", "beta"] = "stable"
    auto_update_enabled: bool = True
    update_check_interval_hours: int = 6
    db_path: str = Field(default_factory=default_db_path)
    pairing_code_ttl_seconds: int = 300
    auto_cut: bool = True
    feed_lines_after_print: int = 4
    mock_output_dir: str = Field(default_factory=default_mock_dir)


def load_settings(config_path: str | Path | None = None) -> Settings:
    """Load settings from JSON config file (if present) overlaid with env vars."""
    path = Path(config_path or os.environ.get("BRIDGE_CONFIG") or default_config_path())
    if path.exists():
        raw = json.loads(path.read_text(encoding="utf-8"))
        return Settings(**raw)
    return Settings()


def save_settings(settings: Settings, config_path: str | Path | None = None) -> Path:
    """Persist user settings to JSON config file without touching SQLite credentials."""
    path = Path(config_path or os.environ.get("BRIDGE_CONFIG") or default_config_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(settings.model_dump_json(indent=2), encoding="utf-8")
    return path
