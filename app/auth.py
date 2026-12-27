"""Device pairing and bearer-token authentication for Shakoria Print Bridge."""

from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, Request, status

from app.db import Database, utc_now_iso
from app.models import PairResponse


def hash_secret(secret: str) -> str:
    """Return SHA-256 hex digest of a pairing code or bearer token."""
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()


def create_pairing_code(
    db: Database,
    label: str = "POS Device",
    ttl_seconds: int = 300,
) -> tuple[str, str]:
    """Generate a one-time pairing code and persist its hash in SQLite."""
    # 6-digit numeric code (easy to type on mobile or encode in QR)
    code = f"{secrets.randbelow(900000) + 100000}"
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()
    expires_at = (now + timedelta(seconds=ttl_seconds)).isoformat()

    with db.connection() as conn:
        conn.execute(
            "DELETE FROM pairing_codes WHERE used_at IS NOT NULL OR expires_at < ?",
            (now_iso,),
        )
        conn.execute(
            """
            INSERT INTO pairing_codes (code_hash, label, expires_at, used_at, created_at)
            VALUES (?, ?, ?, NULL, ?)
            """,
            (hash_secret(code), label, expires_at, now_iso),
        )
    return code, expires_at


def redeem_pairing_code(
    db: Database,
    pairing_code: str,
    device_name: str,
    device_type: str,
) -> PairResponse:
    """Validate and consume a one-time pairing code, issuing a device bearer token."""
    code_hash = hash_secret(pairing_code.strip())
    now_iso = utc_now_iso()

    with db.connection() as conn:
        row = conn.execute(
            "SELECT code_hash, expires_at, used_at FROM pairing_codes WHERE code_hash = ?",
            (code_hash,),
        ).fetchone()

        if not row:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid pairing code.",
            )
        if row["used_at"] is not None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Pairing code has already been used.",
            )
        if row["expires_at"] < now_iso:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Pairing code has expired. Generate a new code on the host PC.",
            )

        device_id = str(uuid.uuid4())
        token = f"spb_{secrets.token_urlsafe(32)}"
        conn.execute(
            "UPDATE pairing_codes SET used_at = ? WHERE code_hash = ?",
            (now_iso, code_hash),
        )
        conn.execute(
            """
            INSERT INTO devices (id, name, device_type, token_hash, created_at, last_seen_at, revoked)
            VALUES (?, ?, ?, ?, ?, ?, 0)
            """,
            (device_id, device_name, device_type, hash_secret(token), now_iso, now_iso),
        )

    return PairResponse(
        device_id=device_id,
        device_name=device_name,
        device_type=device_type,
        token=token,
        paired_at=now_iso,
        bridge_id=db.get_or_create_bridge_id(),
    )


def list_devices(db: Database) -> list[dict]:
    with db.connection() as conn:
        rows = conn.execute(
            "SELECT id, name, device_type, created_at, last_seen_at, revoked FROM devices ORDER BY created_at DESC"
        ).fetchall()
    return [
        {
            "id": r["id"],
            "name": r["name"],
            "device_type": r["device_type"],
            "created_at": r["created_at"],
            "last_seen_at": r["last_seen_at"],
            "revoked": bool(r["revoked"]),
        }
        for r in rows
    ]


def rename_device(db: Database, device_id: str, new_name: str) -> dict:
    with db.connection() as conn:
        cur = conn.execute("UPDATE devices SET name = ? WHERE id = ?", (new_name.strip(), device_id))
        if cur.rowcount == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found.")
        row = conn.execute(
            "SELECT id, name, device_type, created_at, last_seen_at, revoked FROM devices WHERE id = ?",
            (device_id,),
        ).fetchone()
    return {
        "id": row["id"],
        "name": row["name"],
        "device_type": row["device_type"],
        "created_at": row["created_at"],
        "last_seen_at": row["last_seen_at"],
        "revoked": bool(row["revoked"]),
    }


def revoke_device(db: Database, device_id: str) -> dict:
    with db.connection() as conn:
        cur = conn.execute("UPDATE devices SET revoked = 1 WHERE id = ?", (device_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found.")
        row = conn.execute(
            "SELECT id, name, device_type, created_at, last_seen_at, revoked FROM devices WHERE id = ?",
            (device_id,),
        ).fetchone()
    return {
        "id": row["id"],
        "name": row["name"],
        "device_type": row["device_type"],
        "created_at": row["created_at"],
        "last_seen_at": row["last_seen_at"],
        "revoked": bool(row["revoked"]),
    }


def revoke_all_devices(db: Database, keep_device_type: str | None = None) -> int:
    with db.connection() as conn:
        if keep_device_type:
            cur = conn.execute("UPDATE devices SET revoked = 1 WHERE device_type != ?", (keep_device_type,))
        else:
            cur = conn.execute("UPDATE devices SET revoked = 1")
        return cur.rowcount


def get_current_device(request: Request) -> dict:
    """FastAPI dependency that authenticates Bearer token against SQLite devices table."""
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header. Expected: Bearer <token>.",
        )

    token = auth_header.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Empty bearer token.",
        )

    db: Database = request.app.state.db
    token_hash = hash_secret(token)
    now_iso = utc_now_iso()

    with db.connection() as conn:
        row = conn.execute(
            "SELECT id, name, device_type, revoked FROM devices WHERE token_hash = ?",
            (token_hash,),
        ).fetchone()
        if not row or row["revoked"]:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Device token is invalid or revoked.",
            )
        conn.execute(
            "UPDATE devices SET last_seen_at = ? WHERE id = ?",
            (now_iso, row["id"]),
        )
        return dict(row)


def require_localhost(request: Request) -> None:
    """Restrict local admin actions (e.g., minting pairing codes) to the host PC."""
    client_host = request.client.host if request.client else ""
    if client_host not in ("127.0.0.1", "::1", "localhost", "testclient"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Pairing codes can only be generated locally on the Windows host PC.",
        )
