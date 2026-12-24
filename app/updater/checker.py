"""Background GitHub Releases update checker and downloader."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import httpx

from app import __version__
from app.paths import get_app_data_dir, setup_logging
from app.updater.manifest import (
    DEFAULT_PUBLIC_KEY_B64,
    UpdateManifest,
    channel_matches,
    is_newer_version,
    verify_file_sha256,
    verify_manifest_signature,
)


logger = setup_logging("shakoria_updater")


@dataclass
class UpdateCheckResult:
    status: str  # "up_to_date", "available", "offline", "error"
    current_version: str
    latest_version: str = ""
    manifest: UpdateManifest | None = None
    zip_path: Path | None = None
    message: str = ""


class UpdateChecker:
    """Checks GitHub Releases for signed, SHA-256-verified updates."""

    def __init__(
        self,
        repo: str,
        channel: str = "stable",
        current_version: str = __version__,
        public_key_b64: str = DEFAULT_PUBLIC_KEY_B64,
    ) -> None:
        self.repo = repo
        self.channel = channel
        self.current_version = current_version
        self.public_key_b64 = public_key_b64

    def _github_headers(self) -> dict[str, str]:
        return {"Accept": "application/vnd.github+json", "User-Agent": "ShakoriaPrintBridge-Updater"}

    def check_and_download(self, download: bool = True) -> UpdateCheckResult:
        api_url = f"https://api.github.com/repos/{self.repo}/releases"
        try:
            with httpx.Client(timeout=10.0, follow_redirects=True) as client:
                res = client.get(api_url, headers=self._github_headers())
                if res.status_code == 404:
                    return UpdateCheckResult(
                        status="up_to_date",
                        current_version=self.current_version,
                        message="No published releases found yet.",
                    )
                res.raise_for_status()
                releases = res.json()

                for rel in releases:
                    if rel.get("draft"):
                        continue
                    if rel.get("prerelease") and self.channel != "beta":
                        continue
                    assets = {a["name"]: a["browser_download_url"] for a in rel.get("assets", [])}
                    sig_asset = assets.get("manifest.json.sig") or assets.get("manifest.json.sig.txt")
                    if "manifest.json" not in assets or not sig_asset:
                        continue

                    m_bytes = client.get(assets["manifest.json"]).content
                    sig_text = client.get(sig_asset).text
                    manifest = verify_manifest_signature(m_bytes, sig_text, self.public_key_b64)

                    if not channel_matches(manifest.channel, self.channel):
                        continue
                    if not is_newer_version(manifest.version, self.current_version):
                        return UpdateCheckResult(
                            status="up_to_date",
                            current_version=self.current_version,
                            latest_version=manifest.version,
                            message=f"Up to date (v{self.current_version}).",
                        )

                    zip_path = None
                    if download:
                        staging = get_app_data_dir() / "updates"
                        staging.mkdir(parents=True, exist_ok=True)
                        zip_path = staging / f"ShakoriaPrintBridge-{manifest.version}.zip"
                        with client.stream("GET", manifest.download_url) as dl:
                            dl.raise_for_status()
                            with zip_path.open("wb") as out:
                                for chunk in dl.iter_bytes(65536):
                                    out.write(chunk)
                        if not verify_file_sha256(zip_path, manifest.sha256):
                            zip_path.unlink(missing_ok=True)
                            raise ValueError("Downloaded update failed SHA-256 integrity check.")

                    return UpdateCheckResult(
                        status="available",
                        current_version=self.current_version,
                        latest_version=manifest.version,
                        manifest=manifest,
                        zip_path=zip_path,
                        message=f"Verified update v{manifest.version} ready.",
                    )

                return UpdateCheckResult(
                    status="up_to_date",
                    current_version=self.current_version,
                    message=f"Up to date (v{self.current_version}).",
                )
        except httpx.HTTPError as exc:
            logger.info("Update check skipped (offline/network): %s", exc)
            return UpdateCheckResult(
                status="offline",
                current_version=self.current_version,
                message="Offline — printing continues normally; will check again later.",
            )
        except Exception as exc:
            logger.warning("Update verification/check error: %s", exc)
            return UpdateCheckResult(
                status="error",
                current_version=self.current_version,
                message=str(exc),
            )
