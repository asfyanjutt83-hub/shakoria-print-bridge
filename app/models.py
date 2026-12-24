"""Pydantic API schemas for Shakoria Print Bridge."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class NetworkInterfaceInfo(BaseModel):
    name: str
    description: str = ""
    kind: Literal["wifi", "ethernet", "other"] = "other"
    ip: str
    has_gateway: bool = False
    is_preferred: bool = False


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    service: str = "shakoria-print-bridge"
    version: str
    driver_mode: str
    default_printer: str
    printer_ready: bool
    printer_detail: str
    queued_jobs: int
    lan_ip: str
    network_interface: str = ""
    usable_ips: list[NetworkInterfaceInfo] = Field(default_factory=list)


class PrinterInfo(BaseModel):
    name: str
    driver_name: str = ""
    port_name: str = ""
    status: str = "unknown"
    is_default: bool = False


class PrintersResponse(BaseModel):
    printers: list[PrinterInfo]
    default_printer: str


class PairRequest(BaseModel):
    pairing_code: str = Field(..., min_length=4, max_length=32)
    device_name: str = Field(..., min_length=1, max_length=100)
    device_type: Literal["desktop", "mobile", "tablet", "cli"] = "desktop"


class PairResponse(BaseModel):
    device_id: str
    device_name: str
    device_type: str
    token: str
    paired_at: str
    bridge_id: str = ""


class DeviceInfo(BaseModel):
    id: str
    name: str
    device_type: str
    created_at: str
    last_seen_at: str
    revoked: bool


class DeviceListResponse(BaseModel):
    devices: list[DeviceInfo]


class DeviceRenameRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)


class PairingCodeCreateRequest(BaseModel):
    label: str = Field(default="POS Device", max_length=100)
    ttl_seconds: Optional[int] = Field(default=None, ge=30, le=3600)


class PairingCodeCreateResponse(BaseModel):
    pairing_code: str
    expires_at: str
    ttl_seconds: int


class PrintRequest(BaseModel):
    idempotency_key: str = Field(..., min_length=4, max_length=128)
    image_base64: str = Field(..., min_length=16)
    receipt_no: str = Field(default="", max_length=64)
    source: Literal["billing", "sales_reprint", "test", "other"] = "billing"
    printer_name: Optional[str] = Field(default=None, max_length=200)
    driver_mode: Optional[Literal["raw", "gdi", "mock"]] = None
    copies: int = Field(default=1, ge=1, le=5)
    paper_width_mm: Optional[int] = Field(default=None, ge=48, le=112)
    cut: Optional[bool] = None


class PrintJobResponse(BaseModel):
    job_id: str
    idempotency_key: str
    device_id: str
    receipt_no: str
    source: str
    printer_name: str
    driver_mode: str
    status: Literal["queued", "printing", "completed", "failed"]
    attempts: int
    error_message: Optional[str] = None
    image_width: Optional[int] = None
    image_height: Optional[int] = None
    duplicate: bool = False
    created_at: str
    updated_at: str
    completed_at: Optional[str] = None


class JobListResponse(BaseModel):
    jobs: list[PrintJobResponse]
    total: int
