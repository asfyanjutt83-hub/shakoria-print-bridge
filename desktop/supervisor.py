"""Independent subprocess supervisor for the FastAPI Print Bridge backend."""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import httpx

from app.config import Settings, load_settings


CREATE_NO_WINDOW = 0x08000000


class BackendSupervisor:
    """Starts, monitors, restarts, and stops the headless FastAPI printing backend."""

    def __init__(self, settings: Settings | None = None, project_root: str | Path | None = None) -> None:
        self.settings = settings or load_settings()
        self.project_root = Path(project_root or Path(__file__).resolve().parent.parent)
        self.process: subprocess.Popen | None = None
        self._managed_by_us = False
        self._last_restart_ts = 0.0

    @property
    def health_url(self) -> str:
        return f"http://127.0.0.1:{self.settings.port}/health"

    def is_healthy(self, timeout: float = 1.5) -> bool:
        try:
            res = httpx.get(self.health_url, timeout=timeout)
            return res.status_code == 200
        except Exception:
            return False

    def _build_command(self) -> list[str]:
        if getattr(sys, "frozen", False):
            # Packaged PyInstaller mode: sibling backend executable or same exe with --backend
            backend_exe = Path(sys.executable).with_name("ShakoriaPrintBridgeBackend.exe")
            if backend_exe.exists():
                return [str(backend_exe)]
            return [sys.executable, "--backend"]
        return [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            self.settings.host,
            "--port",
            str(self.settings.port),
        ]

    def start(self, wait_ready_seconds: float = 8.0) -> bool:
        """Start the backend if not already running; returns True if healthy."""
        if self.is_healthy(timeout=1.0):
            self._managed_by_us = False
            return True

        if self.process and self.process.poll() is None:
            return self.is_healthy(timeout=1.0)

        cmd = self._build_command()
        kwargs: dict = {
            "cwd": str(self.project_root),
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
            "stdin": subprocess.DEVNULL,
        }
        if os.name == "nt":
            kwargs["creationflags"] = CREATE_NO_WINDOW

        self.process = subprocess.Popen(cmd, **kwargs)
        self._managed_by_us = True

        deadline = time.monotonic() + wait_ready_seconds
        while time.monotonic() < deadline:
            if self.is_healthy(timeout=0.8):
                return True
            if self.process.poll() is not None:
                return False
            time.sleep(0.25)
        return self.is_healthy(timeout=1.0)

    def check_and_recover(self) -> bool:
        """Ensure backend stays alive; auto-restarts if our supervised process crashed."""
        if self.is_healthy(timeout=1.2):
            return True
        now = time.monotonic()
        if now - self._last_restart_ts < 3.0:
            return False
        self._last_restart_ts = now
        return self.start(wait_ready_seconds=6.0)

    def restart(self) -> bool:
        """Restart the supervised backend process cleanly."""
        self.stop()
        time.sleep(0.3)
        return self.start(wait_ready_seconds=8.0)

    def stop(self) -> None:
        """Terminate the supervised backend if we launched it."""
        if self.process and self._managed_by_us and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=4.0)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=2.0)
        self.process = None
        self._managed_by_us = False
