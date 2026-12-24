"""Integration tests for Shakoria Print Bridge FastAPI endpoints."""

from __future__ import annotations

import base64
import io
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.config import Settings
from app.main import create_app


def _sample_receipt_b64() -> str:
    img = Image.new("RGB", (816, 600), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, 796, 580], outline=(0, 0, 0), width=4)
    draw.text((60, 60), "SHAKORIA DAWA KHANA - TEST RECEIPT", fill=(0, 0, 0))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _make_client(tmp_path: Path) -> TestClient:
    settings = Settings(
        driver_mode="mock",
        default_printer="Mock Thermal 80mm",
        db_path=str(tmp_path / "bridge.db"),
        mock_output_dir=str(tmp_path / "mock_prints"),
        allowed_origins=["https://honey-pos.asfyanjutt63.workers.dev"],
    )
    app = create_app(settings)
    return TestClient(app)


def test_health_and_unauthenticated_protection(tmp_path: Path):
    with _make_client(tmp_path) as client:
        res = client.get("/health")
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "ok"
        assert body["printer_ready"] is True

        # Protected endpoints must reject missing auth
        assert client.get("/printers").status_code == 401
        assert client.get("/jobs").status_code == 401
        assert client.post("/print", json={"idempotency_key": "k1", "image_base64": "abc"}).status_code == 401


def test_pairing_printing_idempotency_and_retry(tmp_path: Path):
    with _make_client(tmp_path) as client:
        # 1. Mint one-time pairing code
        code_res = client.post("/pair/code", json={"label": "Counter PC"})
        assert code_res.status_code == 200
        code = code_res.json()["pairing_code"]

        # 2. Redeem pairing code
        pair_res = client.post(
            "/pair",
            json={"pairing_code": code, "device_name": "Counter Chrome", "device_type": "desktop"},
        )
        assert pair_res.status_code == 200
        token = pair_res.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 3. Reusing the same pairing code must fail
        reuse_res = client.post(
            "/pair",
            json={"pairing_code": code, "device_name": "Rogue", "device_type": "mobile"},
        )
        assert reuse_res.status_code == 401

        # 4. List printers
        printers_res = client.get("/printers", headers=headers)
        assert printers_res.status_code == 200
        assert printers_res.json()["printers"][0]["name"] == "Mock Thermal 80mm"

        # 5. Submit print job
        payload = {
            "idempotency_key": "sale-123456-print-1",
            "image_base64": _sample_receipt_b64(),
            "receipt_no": "SK-123456",
            "source": "billing",
        }
        p1 = client.post("/print", json=payload, headers=headers)
        assert p1.status_code == 200
        j1 = p1.json()
        assert j1["status"] == "completed"
        assert j1["duplicate"] is False
        assert j1["image_width"] == 576
        assert j1["attempts"] == 1

        # 6. Duplicate idempotency_key must NOT reprint
        p2 = client.post("/print", json=payload, headers=headers)
        assert p2.status_code == 200
        j2 = p2.json()
        assert j2["job_id"] == j1["job_id"]
        assert j2["duplicate"] is True
        assert j2["attempts"] == 1

        # 7. Query jobs and retry independently
        jobs_res = client.get("/jobs", headers=headers)
        assert jobs_res.status_code == 200
        assert jobs_res.json()["total"] == 1

        detail_res = client.get(f"/jobs/{j1['job_id']}", headers=headers)
        assert detail_res.status_code == 200
        assert detail_res.json()["receipt_no"] == "SK-123456"

        retry_res = client.post(f"/jobs/{j1['job_id']}/retry", headers=headers)
        assert retry_res.status_code == 200
        assert retry_res.json()["attempts"] == 2
        assert retry_res.json()["status"] == "completed"


def test_cors_and_private_network_access_preflight(tmp_path: Path):
    with _make_client(tmp_path) as client:
        res = client.options(
            "/print",
            headers={
                "Origin": "https://honey-pos.asfyanjutt63.workers.dev",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Authorization, Content-Type",
                "Access-Control-Request-Private-Network": "true",
            },
        )
        assert res.status_code == 200
        assert res.headers.get("access-control-allow-origin") == "https://honey-pos.asfyanjutt63.workers.dev"
        assert res.headers.get("access-control-allow-private-network") == "true"
