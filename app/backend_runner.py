"""Frozen/standalone entry point for the headless FastAPI Print Bridge backend."""

from __future__ import annotations

import uvicorn

from app.config import load_settings
from app.main import create_app
from app.paths import setup_logging


def main() -> int:
    logger = setup_logging("shakoria_backend")
    settings = load_settings()
    logger.info(
        "Starting Shakoria Print Bridge backend on %s:%s (printer=%s, mode=%s)",
        settings.host,
        settings.port,
        settings.default_printer,
        settings.driver_mode,
    )
    app = create_app(settings)
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_config=None,
        access_log=False,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
