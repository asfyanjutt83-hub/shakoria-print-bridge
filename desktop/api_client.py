"""Local HTTP client for communicating with the Shakoria Print Bridge backend."""

from __future__ import annotations

import base64
import io
import json
import uuid
from pathlib import Path

import httpx
from PIL import Image, ImageDraw, ImageFont

from app.config import Settings, load_settings
from app.paths import get_app_data_dir


class BridgeApiClient:
    """Thread-safe synchronous client for the local Print Bridge REST API."""

    def __init__(self, base_url: str | None = None, token_path: str | Path | None = None) -> None:
        self.settings: Settings = load_settings()
        self.base_url = (base_url or f"http://127.0.0.1:{self.settings.port}").rstrip("/")
        self.token_path = Path(token_path) if token_path else (get_app_data_dir() / "desktop_client.json")
        self._token: str = self._load_token()

    def _load_token(self) -> str:
        if self.token_path.exists():
            try:
                data = json.loads(self.token_path.read_text(encoding="utf-8"))
                return str(data.get("token", ""))
            except Exception:
                return ""
        return ""

    def _save_token(self, token: str, device_id: str) -> None:
        self._token = token
        self.token_path.parent.mkdir(parents=True, exist_ok=True)
        self.token_path.write_text(
            json.dumps({"token": token, "device_id": device_id}, indent=2),
            encoding="utf-8",
        )

    def ensure_paired(self) -> str:
        """Ensure this desktop GUI has a valid local bearer token for /printers, /jobs, /print."""
        if self._token:
            return self._token
        with httpx.Client(base_url=self.base_url, timeout=5.0) as client:
            code_res = client.post("/pair/code", json={"label": "Shakoria Desktop GUI", "ttl_seconds": 120})
            code_res.raise_for_status()
            code = code_res.json()["pairing_code"]
            pair_res = client.post(
                "/pair",
                json={"pairing_code": code, "device_name": "Shakoria Desktop GUI", "device_type": "desktop"},
            )
            pair_res.raise_for_status()
            data = pair_res.json()
            self._save_token(data["token"], data["device_id"])
            return self._token

    def _auth_headers(self) -> dict[str, str]:
        token = self.ensure_paired()
        return {"Authorization": f"Bearer {token}"}

    def get_health(self) -> dict:
        with httpx.Client(base_url=self.base_url, timeout=3.0) as client:
            res = client.get("/health")
            res.raise_for_status()
            return res.json()

    def get_printers(self) -> dict:
        with httpx.Client(base_url=self.base_url, timeout=4.0) as client:
            res = client.get("/printers", headers=self._auth_headers())
            if res.status_code == 401:
                self._token = ""
                res = client.get("/printers", headers=self._auth_headers())
            res.raise_for_status()
            return res.json()

    def get_jobs(self, limit: int = 50) -> dict:
        with httpx.Client(base_url=self.base_url, timeout=4.0) as client:
            res = client.get("/jobs", params={"limit": limit}, headers=self._auth_headers())
            if res.status_code == 401:
                self._token = ""
                res = client.get("/jobs", params={"limit": limit}, headers=self._auth_headers())
            res.raise_for_status()
            return res.json()

    def retry_job(self, job_id: str) -> dict:
        with httpx.Client(base_url=self.base_url, timeout=12.0) as client:
            res = client.post(f"/jobs/{job_id}/retry", headers=self._auth_headers())
            res.raise_for_status()
            return res.json()

    def mint_pairing_code(self, label: str = "Mobile POS") -> dict:
        with httpx.Client(base_url=self.base_url, timeout=4.0) as client:
            res = client.post("/pair/code", json={"label": label, "ttl_seconds": 300})
            res.raise_for_status()
            return res.json()

    def get_devices(self) -> list[dict]:
        with httpx.Client(base_url=self.base_url, timeout=4.0) as client:
            res = client.get("/devices")
            res.raise_for_status()
            return res.json().get("devices", [])

    def rename_device(self, device_id: str, new_name: str) -> dict:
        with httpx.Client(base_url=self.base_url, timeout=4.0) as client:
            res = client.patch(f"/devices/{device_id}", json={"name": new_name})
            res.raise_for_status()
            return res.json()

    def revoke_device(self, device_id: str) -> dict:
        with httpx.Client(base_url=self.base_url, timeout=4.0) as client:
            res = client.post(f"/devices/{device_id}/revoke")
            res.raise_for_status()
            return res.json()

    def reset_all_devices(self) -> dict:
        with httpx.Client(base_url=self.base_url, timeout=4.0) as client:
            res = client.post("/devices/reset-all")
            res.raise_for_status()
            return res.json()

    def send_test_print(self, printer_name: str | None = None) -> dict:
        """Render a crisp 576px test receipt and submit to POST /print."""
        img = Image.new("RGB", (576, 360), (255, 255, 255))
        draw = ImageDraw.Draw(img)
        try:
            font_lg = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 30)
            font_sm = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 22)
        except OSError:
            font_lg = ImageFont.load_default()
            font_sm = ImageFont.load_default()

        draw.line([(16, 16), (560, 16)], fill=(0, 0, 0), width=4)
        draw.text((76, 32), "SHAKORIA PRINT BRIDGE", fill=(0, 0, 0), font=font_lg)
        draw.text((130, 82), "Desktop Edition Test Print", fill=(0, 0, 0), font=font_sm)
        draw.line([(16, 124), (560, 124)], fill=(0, 0, 0), width=3)
        draw.text((24, 148), f"Printer: {printer_name or self.settings.default_printer}", fill=(0, 0, 0), font=font_sm)
        draw.text((24, 186), "Status: 80mm Silent Printing OK", fill=(0, 0, 0), font=font_sm)
        draw.line([(16, 236), (560, 236)], fill=(0, 0, 0), width=3)
        draw.text((140, 260), "Shakoria Dawa Khana POS", fill=(0, 0, 0), font=font_sm)

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        b64 = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

        payload = {
            "idempotency_key": f"desktop-test-{uuid.uuid4()}",
            "image_base64": b64,
            "receipt_no": "DESKTOP-TEST",
            "source": "test",
            "printer_name": printer_name or self.settings.default_printer,
        }
        with httpx.Client(base_url=self.base_url, timeout=15.0) as client:
            res = client.post("/print", json=payload, headers=self._auth_headers())
            res.raise_for_status()
            return res.json()
