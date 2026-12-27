"""Persistent SQLite print queue with duplicate-job protection and retry support."""

from __future__ import annotations

import threading
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status

from app.config import Settings
from app.db import Database, utc_now_iso
from app.imaging import decode_receipt_image, prepare_monochrome_receipt
from app.models import JobListResponse, PrintJobResponse, PrintRequest
from app.printer import get_driver
from app.printer.base import PrinterError


def _row_to_job(row, duplicate: bool = False) -> PrintJobResponse:
    return PrintJobResponse(
        job_id=row["job_id"],
        idempotency_key=row["idempotency_key"],
        device_id=row["device_id"],
        receipt_no=row["receipt_no"],
        source=row["source"],
        printer_name=row["printer_name"],
        driver_mode=row["driver_mode"],
        status=row["status"],
        attempts=row["attempts"],
        error_message=row["error_message"],
        image_width=row["image_width"],
        image_height=row["image_height"],
        duplicate=duplicate,
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        completed_at=row["completed_at"],
    )


class PrintQueueService:
    """Manages persistent print jobs, idempotency, serialization, and retries."""

    def __init__(self, db: Database, settings: Settings) -> None:
        self.db = db
        self.settings = settings
        self._print_lock = threading.Lock()

    def recover_interrupted_jobs(self) -> int:
        """Mark any jobs left in 'printing' state after an unclean shutdown as 'failed'."""
        now_iso = utc_now_iso()
        with self.db.connection() as conn:
            cur = conn.execute(
                """
                UPDATE print_jobs
                SET status = 'failed',
                    error_message = 'Interrupted by bridge restart; safe to retry.',
                    updated_at = ?
                WHERE status = 'printing'
                """,
                (now_iso,),
            )
            return cur.rowcount

    def submit_job(self, req: PrintRequest, device_id: str) -> PrintJobResponse:
        """Enqueue a print job (or return existing job on duplicate idempotency_key) and print."""
        with self.db.connection() as conn:
            existing = conn.execute(
                "SELECT * FROM print_jobs WHERE idempotency_key = ?",
                (req.idempotency_key,),
            ).fetchone()
            if existing:
                return _row_to_job(existing, duplicate=True)

        # Validate & decode image before persisting
        try:
            raw_img, img_sha256 = decode_receipt_image(req.image_base64)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

        target_width = self.settings.printable_width_px
        if req.paper_width_mm:
            # 80mm -> 576px, 58mm -> 384px proportional to 203 DPI
            target_width = 384 if req.paper_width_mm <= 60 else self.settings.printable_width_px

        prepared = prepare_monochrome_receipt(raw_img, target_width_px=target_width)
        printer_name = req.printer_name or self.settings.default_printer
        driver_mode = req.driver_mode or self.settings.driver_mode
        cut = self.settings.auto_cut if req.cut is None else req.cut
        job_id = str(uuid.uuid4())
        now_iso = utc_now_iso()

        with self.db.connection() as conn:
            conn.execute(
                """
                INSERT INTO print_jobs (
                    job_id, idempotency_key, device_id, receipt_no, source,
                    printer_name, driver_mode, status, attempts, error_message,
                    image_width, image_height, image_sha256, payload_b64,
                    copies, cut, created_at, updated_at, completed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'queued', 0, NULL, ?, ?, ?, ?, ?, ?, ?, ?, NULL)
                """,
                (
                    job_id,
                    req.idempotency_key,
                    device_id,
                    req.receipt_no,
                    req.source,
                    printer_name,
                    driver_mode,
                    prepared.width,
                    prepared.height,
                    img_sha256,
                    req.image_base64,
                    req.copies,
                    1 if cut else 0,
                    now_iso,
                    now_iso,
                ),
            )

        return self._execute_job(job_id, prepared_image=prepared)

    def retry_job(self, job_id: str) -> PrintJobResponse:
        """Retry an existing failed or queued print job independently of POS sale saving."""
        row = self.get_job_row(job_id)
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Print job not found.")
        return self._execute_job(job_id)

    def _execute_job(self, job_id: str, prepared_image=None) -> PrintJobResponse:
        """Serialize physical printer access and update SQLite job status."""
        with self._print_lock:
            row = self.get_job_row(job_id)
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Print job not found.")

            now_iso = utc_now_iso()
            with self.db.connection() as conn:
                conn.execute(
                    """
                    UPDATE print_jobs
                    SET status = 'printing', attempts = attempts + 1, error_message = NULL, updated_at = ?
                    WHERE job_id = ?
                    """,
                    (now_iso, job_id),
                )

            try:
                if prepared_image is None:
                    raw_img, _ = decode_receipt_image(row["payload_b64"])
                    target_w = row["image_width"] or self.settings.printable_width_px
                    prepared_image = prepare_monochrome_receipt(raw_img, target_width_px=target_w)

                driver = get_driver(row["driver_mode"], self.settings)
                title = f"Shakoria {row['receipt_no']}" if row["receipt_no"] else f"Shakoria {job_id[:8]}"
                driver.print_image(
                    printer_name=row["printer_name"],
                    image_1bit=prepared_image,
                    job_title=title,
                    copies=int(row["copies"] or 1),
                    auto_cut=bool(row["cut"]),
                    feed_lines=self.settings.feed_lines_after_print,
                )

                done_iso = utc_now_iso()
                with self.db.connection() as conn:
                    conn.execute(
                        """
                        UPDATE print_jobs
                        SET status = 'completed', error_message = NULL, updated_at = ?, completed_at = ?
                        WHERE job_id = ?
                        """,
                        (done_iso, done_iso, job_id),
                    )
            except (PrinterError, ValueError, Exception) as exc:
                err_iso = utc_now_iso()
                with self.db.connection() as conn:
                    conn.execute(
                        """
                        UPDATE print_jobs
                        SET status = 'failed', error_message = ?, updated_at = ?
                        WHERE job_id = ?
                        """,
                        (str(exc), err_iso, job_id),
                    )

            updated = self.get_job_row(job_id)
            return _row_to_job(updated, duplicate=False)

    def get_job_row(self, job_id: str):
        with self.db.connection() as conn:
            return conn.execute("SELECT * FROM print_jobs WHERE job_id = ?", (job_id,)).fetchone()

    def get_job(self, job_id: str) -> PrintJobResponse:
        row = self.get_job_row(job_id)
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Print job not found.")
        return _row_to_job(row)

    def list_jobs(self, limit: int = 50, status_filter: str | None = None) -> JobListResponse:
        with self.db.connection() as conn:
            if status_filter:
                rows = conn.execute(
                    "SELECT * FROM print_jobs WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                    (status_filter, limit),
                ).fetchall()
                total = conn.execute(
                    "SELECT COUNT(*) FROM print_jobs WHERE status = ?",
                    (status_filter,),
                ).fetchone()[0]
            else:
                rows = conn.execute(
                    "SELECT * FROM print_jobs ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
                total = conn.execute("SELECT COUNT(*) FROM print_jobs").fetchone()[0]

        return JobListResponse(jobs=[_row_to_job(r) for r in rows], total=int(total))

    def count_queued(self) -> int:
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT COUNT(*) FROM print_jobs WHERE status IN ('queued', 'printing')"
            ).fetchone()
            return int(row[0])

    def prune_old_payloads(self, days: int = 30) -> int:
        """Clear base64 image blobs from completed jobs older than `days` while keeping history rows."""
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        with self.db.connection() as conn:
            cur = conn.execute(
                """
                UPDATE print_jobs
                SET payload_b64 = ''
                WHERE status = 'completed' AND payload_b64 != '' AND created_at < ?
                """,
                (cutoff,),
            )
            return cur.rowcount
