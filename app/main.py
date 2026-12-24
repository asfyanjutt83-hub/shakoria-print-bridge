"""FastAPI application for Shakoria Print Bridge."""

from __future__ import annotations

import socket
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.auth import (
    create_pairing_code,
    get_current_device,
    list_devices,
    redeem_pairing_code,
    rename_device,
    require_localhost,
    revoke_all_devices,
    revoke_device,
)
from app.config import Settings, load_settings
from app.db import Database
from app.models import (
    DeviceInfo,
    DeviceListResponse,
    DeviceRenameRequest,
    HealthResponse,
    JobListResponse,
    NetworkInterfaceInfo,
    PairingCodeCreateRequest,
    PairingCodeCreateResponse,
    PairRequest,
    PairResponse,
    PrintersResponse,
    PrintJobResponse,
    PrintRequest,
)
from app.network import get_preferred_lan_ip
from app.printer import get_driver
from app.queue import PrintQueueService


def detect_lan_ip() -> str:
    """Best-effort detection of this PC's preferred shop LAN IPv4 address."""
    ip, _iface, _all = get_preferred_lan_ip()
    return ip


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI Print Bridge application."""
    cfg = settings or load_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.settings = cfg
        app.state.db = Database(cfg.db_path)
        app.state.queue = PrintQueueService(app.state.db, cfg)
        app.state.queue.recover_interrupted_jobs()
        yield

    app = FastAPI(
        title="Shakoria Print Bridge",
        version=__version__,
        description="Silent Local & Wi-Fi 80mm Thermal Receipt Printing Bridge for Shakoria POS",
        lifespan=lifespan,
    )

    # Exact allowed POS origins (no wildcard with credentials) + Chrome Private Network Access
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
        allow_private_network=True,
        max_age=600,
    )

    @app.middleware("http")
    async def local_network_access_headers(request: Request, call_next) -> Response:
        """Support Chrome Private Network Access / Local Network Access preflights."""
        response = await call_next(request)
        if request.headers.get("Access-Control-Request-Private-Network") == "true":
            response.headers["Access-Control-Allow-Private-Network"] = "true"
        return response

    @app.get("/health", response_model=HealthResponse, tags=["system"])
    def health(request: Request) -> HealthResponse:
        s: Settings = request.app.state.settings
        q: PrintQueueService = request.app.state.queue
        driver = get_driver(s.driver_mode, s)
        ready, detail = driver.check_printer(s.default_printer)
        lan_ip, iface_name, interfaces = get_preferred_lan_ip()
        return HealthResponse(
            status="ok" if ready else "degraded",
            version=__version__,
            driver_mode=s.driver_mode,
            default_printer=s.default_printer,
            printer_ready=ready,
            printer_detail=detail,
            queued_jobs=q.count_queued(),
            lan_ip=lan_ip,
            network_interface=iface_name,
            usable_ips=[
                NetworkInterfaceInfo(
                    name=i.name,
                    description=i.description,
                    kind=i.kind,
                    ip=i.ip,
                    has_gateway=i.has_gateway,
                    is_preferred=i.is_preferred,
                )
                for i in interfaces
            ],
        )

    @app.post(
        "/pair/code",
        response_model=PairingCodeCreateResponse,
        dependencies=[Depends(require_localhost)],
        tags=["auth"],
    )
    def generate_pairing_code(
        body: PairingCodeCreateRequest,
        request: Request,
    ) -> PairingCodeCreateResponse:
        s: Settings = request.app.state.settings
        ttl = body.ttl_seconds or s.pairing_code_ttl_seconds
        code, expires_at = create_pairing_code(
            request.app.state.db,
            label=body.label,
            ttl_seconds=ttl,
        )
        return PairingCodeCreateResponse(
            pairing_code=code,
            expires_at=expires_at,
            ttl_seconds=ttl,
        )

    @app.post("/pair", response_model=PairResponse, tags=["auth"])
    def pair_device(body: PairRequest, request: Request) -> PairResponse:
        return redeem_pairing_code(
            db=request.app.state.db,
            pairing_code=body.pairing_code,
            device_name=body.device_name,
            device_type=body.device_type,
        )

    @app.get("/bridge/identity", tags=["auth"])
    def bridge_identity(
        request: Request,
        device: dict = Depends(get_current_device),
    ) -> dict:
        s: Settings = request.app.state.settings
        lan_ip, iface_name, interfaces = get_preferred_lan_ip()
        return {
            "bridge_id": request.app.state.db.get_or_create_bridge_id(),
            "device_id": device["id"],
            "device_name": device["name"],
            "lan_ip": lan_ip,
            "network_interface": iface_name,
            "port": s.port,
            "usable_ips": [i.ip for i in interfaces],
        }

    @app.get(
        "/devices",
        response_model=DeviceListResponse,
        dependencies=[Depends(require_localhost)],
        tags=["devices"],
    )
    def get_devices(request: Request) -> DeviceListResponse:
        rows = list_devices(request.app.state.db)
        return DeviceListResponse(devices=[DeviceInfo(**r) for r in rows])

    @app.patch(
        "/devices/{device_id}",
        response_model=DeviceInfo,
        dependencies=[Depends(require_localhost)],
        tags=["devices"],
    )
    def patch_device(
        device_id: str,
        body: DeviceRenameRequest,
        request: Request,
    ) -> DeviceInfo:
        return DeviceInfo(**rename_device(request.app.state.db, device_id, body.name))

    @app.post(
        "/devices/{device_id}/revoke",
        response_model=DeviceInfo,
        dependencies=[Depends(require_localhost)],
        tags=["devices"],
    )
    def post_revoke_device(device_id: str, request: Request) -> DeviceInfo:
        return DeviceInfo(**revoke_device(request.app.state.db, device_id))

    @app.post(
        "/devices/reset-all",
        dependencies=[Depends(require_localhost)],
        tags=["devices"],
    )
    def post_reset_all_devices(request: Request) -> dict:
        count = revoke_all_devices(request.app.state.db)
        return {"revoked_count": count}

    @app.get("/printers", response_model=PrintersResponse, tags=["printers"])
    def list_printers(
        request: Request,
        _device: dict = Depends(get_current_device),
    ) -> PrintersResponse:
        s: Settings = request.app.state.settings
        driver = get_driver(s.driver_mode, s)
        return PrintersResponse(
            printers=driver.list_printers(s.default_printer),
            default_printer=s.default_printer,
        )

    @app.post("/print", response_model=PrintJobResponse, tags=["printing"])
    def submit_print(
        body: PrintRequest,
        request: Request,
        device: dict = Depends(get_current_device),
    ) -> PrintJobResponse:
        q: PrintQueueService = request.app.state.queue
        return q.submit_job(body, device_id=device["id"])

    @app.get("/jobs", response_model=JobListResponse, tags=["jobs"])
    def get_jobs(
        request: Request,
        limit: int = Query(default=50, ge=1, le=200),
        status_filter: str | None = Query(default=None, alias="status"),
        _device: dict = Depends(get_current_device),
    ) -> JobListResponse:
        q: PrintQueueService = request.app.state.queue
        return q.list_jobs(limit=limit, status_filter=status_filter)

    @app.get("/jobs/{job_id}", response_model=PrintJobResponse, tags=["jobs"])
    def get_job_detail(
        job_id: str,
        request: Request,
        _device: dict = Depends(get_current_device),
    ) -> PrintJobResponse:
        q: PrintQueueService = request.app.state.queue
        return q.get_job(job_id)

    @app.post("/jobs/{job_id}/retry", response_model=PrintJobResponse, tags=["jobs"])
    def retry_print_job(
        job_id: str,
        request: Request,
        _device: dict = Depends(get_current_device),
    ) -> PrintJobResponse:
        q: PrintQueueService = request.app.state.queue
        return q.retry_job(job_id)

    return app


app = create_app()
