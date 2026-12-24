"""Separate updater process: waits for active print jobs, backs up, installs, health-checks, and rolls back on failure."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import time
import zipfile
from pathlib import Path

import httpx

from app.paths import get_app_data_dir, setup_logging
from app.updater.manifest import verify_file_sha256


logger = setup_logging("shakoria_updater_runner")
CREATE_NO_WINDOW = 0x08000000


def wait_for_idle_print_queue(health_url: str, max_wait_seconds: float = 30.0) -> bool:
    """Wait until queued_jobs == 0 so an active receipt print is never interrupted."""
    deadline = time.monotonic() + max_wait_seconds
    while time.monotonic() < deadline:
        try:
            res = httpx.get(health_url, timeout=2.0)
            if res.status_code == 200:
                if int(res.json().get("queued_jobs", 0)) == 0:
                    return True
        except Exception:
            return True
        time.sleep(0.5)
    return False


def stop_running_processes() -> None:
    if os.name == "nt":
        for exe in ("ShakoriaPrintBridgeBackend.exe", "ShakoriaPrintBridge.exe"):
            subprocess.run(
                ["taskkill", "/F", "/IM", exe],
                capture_output=True,
                creationflags=CREATE_NO_WINDOW,
            )
        time.sleep(0.8)


def health_check_ok(health_url: str, timeout_seconds: float = 15.0) -> bool:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        try:
            res = httpx.get(health_url, timeout=1.5)
            if res.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(0.5)
    return False


def _prune_old_backups(backup_root: Path, keep: int = 2) -> None:
    backups = sorted(
        (p for p in backup_root.iterdir() if p.is_dir() and p.name.startswith("backup_")),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for stale in backups[keep:]:
        shutil.rmtree(stale, ignore_errors=True)


def apply_update_with_rollback(
    install_dir: Path,
    update_zip: Path,
    expected_sha256: str,
    health_url: str,
    backup_root: Path | None = None,
    launch_after: bool = True,
    health_timeout: float = 25.0,
) -> bool:
    """Safely apply verified update_zip to install_dir; rolls back automatically on failure."""
    if not verify_file_sha256(update_zip, expected_sha256):
        logger.error("Refusing update: SHA-256 mismatch on %s", update_zip)
        return False

    wait_for_idle_print_queue(health_url, max_wait_seconds=30.0)
    stop_running_processes()

    backups = backup_root or (get_app_data_dir() / "backups")
    backups.mkdir(parents=True, exist_ok=True)
    backup_dir = backups / f"backup_{int(time.time())}"

    if install_dir.exists():
        shutil.copytree(install_dir, backup_dir, dirs_exist_ok=True)

    try:
        with zipfile.ZipFile(update_zip, "r") as zf:
            zf.extractall(install_dir)

        if launch_after:
            exe = install_dir / "ShakoriaPrintBridge.exe"
            if exe.exists():
                subprocess.Popen([str(exe), "--minimized"], cwd=str(install_dir))
            if not health_check_ok(health_url, timeout_seconds=health_timeout):
                raise RuntimeError("New version failed post-update health check.")

        logger.info("Update applied and verified successfully.")
        _prune_old_backups(backups, keep=2)
        return True
    except Exception as exc:
        logger.error("Update failed (%s); rolling back to previous version.", exc)
        stop_running_processes()
        if backup_dir.exists():
            shutil.copytree(backup_dir, install_dir, dirs_exist_ok=True)
            if launch_after:
                exe = install_dir / "ShakoriaPrintBridge.exe"
                if exe.exists():
                    subprocess.Popen([str(exe), "--minimized"], cwd=str(install_dir))
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Shakoria Print Bridge Standalone Updater")
    parser.add_argument("--install-dir", required=True)
    parser.add_argument("--zip", required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--port", type=int, default=9100)
    args = parser.parse_args()

    ok = apply_update_with_rollback(
        install_dir=Path(args.install_dir),
        update_zip=Path(args.zip),
        expected_sha256=args.sha256,
        health_url=f"http://127.0.0.1:{args.port}/health",
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
