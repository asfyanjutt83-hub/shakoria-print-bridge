"""Automated tests for signed manifest verification, SHA-256 checks, and automatic rollback."""

from __future__ import annotations

import base64
import hashlib
import json
import zipfile
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from app.updater import runner
from app.updater.manifest import (
    channel_matches,
    is_newer_version,
    verify_file_sha256,
    verify_manifest_signature,
)


def test_semver_and_channel_matching():
    assert is_newer_version("1.1.0", "1.0.0") is True
    assert is_newer_version("1.0.1", "1.0.0") is True
    assert is_newer_version("1.0.0", "1.0.0") is False
    assert is_newer_version("0.9.9", "1.0.0") is False

    assert channel_matches("stable", "stable") is True
    assert channel_matches("beta", "stable") is False
    assert channel_matches("stable", "beta") is True
    assert channel_matches("beta", "beta") is True


def test_signed_manifest_and_tamper_rejection(tmp_path: Path):
    priv = Ed25519PrivateKey.generate()
    pub_b64 = base64.b64encode(priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)).decode("ascii")

    payload_file = tmp_path / "update.zip"
    payload_file.write_bytes(b"shakoria-update-bytes")
    sha = hashlib.sha256(payload_file.read_bytes()).hexdigest()

    manifest = {
        "version": "1.1.0",
        "channel": "stable",
        "download_url": "https://example.com/update.zip",
        "sha256": sha,
    }
    manifest_bytes = json.dumps(manifest).encode("utf-8")
    sig_b64 = base64.b64encode(priv.sign(manifest_bytes)).decode("ascii")

    parsed = verify_manifest_signature(manifest_bytes, sig_b64, pub_b64)
    assert parsed.version == "1.1.0"
    assert verify_file_sha256(payload_file, parsed.sha256) is True

    # Tampered manifest must be rejected
    tampered = json.dumps({**manifest, "download_url": "https://evil.example/evil.zip"}).encode("utf-8")
    with pytest.raises(ValueError):
        verify_manifest_signature(tampered, sig_b64, pub_b64)

    # Corrupted file must fail SHA-256
    payload_file.write_bytes(b"corrupted")
    assert verify_file_sha256(payload_file, parsed.sha256) is False


def test_apply_update_success_and_automatic_rollback(tmp_path: Path, monkeypatch):
    install_dir = tmp_path / "install"
    install_dir.mkdir()
    (install_dir / "version.txt").write_text("1.0.0", encoding="utf-8")

    zip_path = tmp_path / "update_2.0.0.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("version.txt", "2.0.0")
    sha = hashlib.sha256(zip_path.read_bytes()).hexdigest()

    monkeypatch.setattr(runner, "stop_running_processes", lambda: None)
    monkeypatch.setattr(runner, "wait_for_idle_print_queue", lambda *_a, **_kw: True)

    # 1. Simulate failed post-update health check -> must automatically roll back to 1.0.0
    monkeypatch.setattr(runner, "health_check_ok", lambda *_a, **_kw: False)
    ok_fail = runner.apply_update_with_rollback(
        install_dir=install_dir,
        update_zip=zip_path,
        expected_sha256=sha,
        health_url="http://127.0.0.1:9100/health",
        backup_root=tmp_path / "backups",
        launch_after=True,
        health_timeout=0.5,
    )
    assert ok_fail is False
    assert (install_dir / "version.txt").read_text(encoding="utf-8") == "1.0.0"

    # 2. Simulate healthy post-update startup -> 2.0.0 remains installed
    monkeypatch.setattr(runner, "health_check_ok", lambda *_a, **_kw: True)
    ok_pass = runner.apply_update_with_rollback(
        install_dir=install_dir,
        update_zip=zip_path,
        expected_sha256=sha,
        health_url="http://127.0.0.1:9100/health",
        backup_root=tmp_path / "backups",
        launch_after=True,
        health_timeout=0.5,
    )
    assert ok_pass is True
    assert (install_dir / "version.txt").read_text(encoding="utf-8") == "2.0.0"
