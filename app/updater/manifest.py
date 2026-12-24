"""Ed25519 manifest signature verification, SHA-256 checksums, and semver comparison."""

from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


# Default pinned Ed25519 public key (32 raw bytes, base64-encoded).
# Generate a release keypair with `python scripts/sign_release.py --keygen`
# and embed your public key here before publishing GitHub Releases.
DEFAULT_PUBLIC_KEY_B64 = "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY="


@dataclass(frozen=True)
class UpdateManifest:
    version: str
    channel: str
    download_url: str
    sha256: str
    published_at: str = ""
    notes: str = ""


def parse_semver(version: str) -> tuple[int, int, int]:
    """Parse 'v1.2.3' or '1.2.3-beta.1' into comparable (major, minor, patch)."""
    clean = version.strip().lstrip("vV").split("-", 1)[0]
    parts = [int(p) for p in clean.split(".")[:3]]
    while len(parts) < 3:
        parts.append(0)
    return (parts[0], parts[1], parts[2])


def is_newer_version(candidate: str, current: str) -> bool:
    return parse_semver(candidate) > parse_semver(current)


def channel_matches(manifest_channel: str, subscribed_channel: str) -> bool:
    if subscribed_channel == "beta":
        return manifest_channel in ("stable", "beta")
    return manifest_channel == "stable"


def verify_manifest_signature(
    manifest_bytes: bytes,
    signature_b64: str,
    public_key_b64: str = DEFAULT_PUBLIC_KEY_B64,
) -> UpdateManifest:
    """Verify Ed25519 signature over manifest_bytes and return parsed UpdateManifest."""
    try:
        pub_raw = base64.b64decode(public_key_b64.strip())
        sig_raw = base64.b64decode(signature_b64.strip())
        pub = Ed25519PublicKey.from_public_bytes(pub_raw)
        pub.verify(sig_raw, manifest_bytes)
    except (InvalidSignature, ValueError, Exception) as exc:
        raise ValueError(f"Release manifest signature verification failed: {exc}") from exc

    data = json.loads(manifest_bytes.decode("utf-8"))
    for req in ("version", "channel", "download_url", "sha256"):
        if not data.get(req):
            raise ValueError(f"Release manifest missing required field: {req}")

    return UpdateManifest(
        version=str(data["version"]),
        channel=str(data["channel"]),
        download_url=str(data["download_url"]),
        sha256=str(data["sha256"]).lower(),
        published_at=str(data.get("published_at", "")),
        notes=str(data.get("notes", "")),
    )


def verify_file_sha256(file_path: str | Path, expected_sha256: str) -> bool:
    """Compute SHA-256 of file_path and compare against expected_sha256."""
    h = hashlib.sha256()
    with Path(file_path).open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().lower() == expected_sha256.strip().lower()
