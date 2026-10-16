from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from backend.db.database import get_connection, init_db
from backend.services.config import ROOT_DIR, settings


PENDING = "pending_approval"
APPROVED = "approved"
DENIED = "denied"
SUBMITTED = "submitted"
SUBMITTING = "submitting"


def _default_db_path() -> Path:
    configured = Path(settings.database_path)
    if not configured.is_absolute():
        configured = ROOT_DIR / configured
    return init_db(configured)


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _json_dumps(value: Any) -> str:
    return json.dumps(value or [], ensure_ascii=True)


def _row_to_dict(row: Any) -> dict[str, Any]:
    if row is None:
        return {}
    data = dict(row)
    for key in ("filled_fields_json", "needs_review_json"):
        raw = data.get(key)
        try:
            data[key.removesuffix("_json")] = json.loads(raw) if raw else []
        except json.JSONDecodeError:
            data[key.removesuffix("_json")] = []
    return data


def get_review_request(
    review_id: str,
    *,
    db_path: Path | None = None,
) -> dict[str, Any]:
    with get_connection(db_path or _default_db_path()) as conn:
        row = conn.execute(
            """
            SELECT r.*, j.company, j.title, j.url, j.match_score
            FROM application_review_requests r
            JOIN jobs j ON j.id = r.job_id
            WHERE r.id = ?
            """,
            (review_id,),
        ).fetchone()
    return _row_to_dict(row)


def claim_review_for_submission(
    review_id: str,
    *,
    db_path: Path | None = None,
) -> bool:
    """Atomically claim an approved review so it cannot be submitted twice.

    A claim is intentionally fail-closed: if the process stops after claiming,
    the review stays in the submitting state for manual reconciliation rather
    than risking a duplicate external application.
    """
    now = _now_iso()
    with get_connection(db_path or _default_db_path()) as conn:
        cursor = conn.execute(
            """
            UPDATE application_review_requests
            SET status = ?, updated_at = ?
            WHERE id = ? AND status = ?
            """,
            (SUBMITTING, now, review_id, APPROVED),
        )
        conn.commit()
        return cursor.rowcount == 1


def create_or_update_review_request(
    *,
    job_id: str,
    screenshot_path: str,
    platform: str = "",
    filled_fields: list[str] | None = None,
    needs_review: list[dict[str, str]] | None = None,
    post_submit_screenshot_path: str = "",
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Persist the human approval gate for a filled application.

    A job can have only one open approval request. Re-running fill refreshes
    the screenshot and field evidence instead of creating duplicates.
    """
    now = _now_iso()
    with get_connection(db_path or _default_db_path()) as conn:
        existing = conn.execute(
            """
            SELECT id
            FROM application_review_requests
            WHERE job_id = ? AND status = ?
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (job_id, PENDING),
        ).fetchone()
        if existing:
            review_id = existing["id"]
            conn.execute(
                """
                UPDATE application_review_requests
                SET screenshot_path = ?,
                    post_submit_screenshot_path = ?,
                    platform = ?,
                    filled_fields_json = ?,
                    needs_review_json = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    screenshot_path,
                    post_submit_screenshot_path,
                    platform,
                    _json_dumps(filled_fields),
                    _json_dumps(needs_review),
                    now,
                    review_id,
                ),
            )
        else:
            review_id = uuid4().hex
            conn.execute(
                """
                INSERT INTO application_review_requests (
                  id, job_id, status, screenshot_path, post_submit_screenshot_path,
                  platform, filled_fields_json, needs_review_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    review_id,
                    job_id,
                    PENDING,
                    screenshot_path,
                    post_submit_screenshot_path,
                    platform,
                    _json_dumps(filled_fields),
                    _json_dumps(needs_review),
                    now,
                    now,
                ),
            )
        conn.commit()
        row = conn.execute(
            """
            SELECT r.*, j.company, j.title, j.url
            FROM application_review_requests r
            JOIN jobs j ON j.id = r.job_id
            WHERE r.id = ?
            """,
            (review_id,),
        ).fetchone()
    return _row_to_dict(row)


def record_review_decision(
    review_id: str,
    *,
    decision: str,
    notes: str = "",
    db_path: Path | None = None,
) -> dict[str, Any]:
    normalized = str(decision or "").strip().lower()
    if normalized not in {APPROVED, DENIED}:
        raise ValueError("decision must be 'approved' or 'denied'")
    now = _now_iso()
    with get_connection(db_path or _default_db_path()) as conn:
        existing = conn.execute(
            "SELECT id, status FROM application_review_requests WHERE id = ?",
            (review_id,),
        ).fetchone()
        if not existing:
            raise ValueError(f"review request not found: {review_id}")
        if existing["status"] not in {PENDING, APPROVED}:
            raise ValueError(
                f"review request cannot be changed from status {existing['status']!r}"
            )
        cursor = conn.execute(
            """
            UPDATE application_review_requests
            SET status = ?,
                decision = ?,
                decision_notes = ?,
                decided_at = ?,
                updated_at = ?
            WHERE id = ? AND status IN (?, ?)
            """,
            (normalized, normalized, notes, now, now, review_id, PENDING, APPROVED),
        )
        if cursor.rowcount != 1:
            raise ValueError("review request state changed; reload before deciding")
        conn.commit()
        row = conn.execute(
            """
            SELECT r.*, j.company, j.title, j.url
            FROM application_review_requests r
            JOIN jobs j ON j.id = r.job_id
            WHERE r.id = ?
            """,
            (review_id,),
        ).fetchone()
    return _row_to_dict(row)


def mark_review_submitted(
    review_id: str,
    *,
    post_submit_screenshot_path: str = "",
    notes: str = "",
    db_path: Path | None = None,
) -> dict[str, Any]:
    now = _now_iso()
    with get_connection(db_path or _default_db_path()) as conn:
        existing = conn.execute(
            "SELECT id, status FROM application_review_requests WHERE id = ?",
            (review_id,),
        ).fetchone()
        if not existing:
            raise ValueError(f"review request not found: {review_id}")
        if existing["status"] != SUBMITTING:
            raise ValueError(
                f"review request cannot be marked submitted from status {existing['status']!r}"
            )
        cursor = conn.execute(
            """
            UPDATE application_review_requests
            SET status = ?,
                post_submit_screenshot_path = COALESCE(NULLIF(?, ''), post_submit_screenshot_path),
                decision_notes = CASE
                    WHEN ? = '' THEN decision_notes
                    WHEN decision_notes IS NULL OR decision_notes = '' THEN ?
                    ELSE decision_notes || CHAR(10) || ?
                END,
                updated_at = ?
            WHERE id = ? AND status = ?
            """,
            (
                SUBMITTED,
                post_submit_screenshot_path,
                notes,
                notes,
                notes,
                now,
                review_id,
                SUBMITTING,
            ),
        )
        if cursor.rowcount != 1:
            raise ValueError("review request state changed; reload before marking submitted")
        conn.commit()
    return get_review_request(review_id, db_path=db_path)



def reopen_review_after_confirmed_no_submission(
    review_id: str,
    *,
    evidence: str,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Return a stuck submission claim to approved only with explicit evidence.

    This is a manual recovery operation. The caller must verify the application
    was not submitted; an ambiguous browser result is not sufficient evidence.
    """
    evidence_text = str(evidence or "").strip()
    if not evidence_text:
        raise ValueError("evidence is required to reconcile a submission claim")
    now = _now_iso()
    audit_note = f"[{now}] Reconciled as not submitted; evidence: {evidence_text}"
    with get_connection(db_path or _default_db_path()) as conn:
        cursor = conn.execute(
            """
            UPDATE application_review_requests
            SET status = ?,
                decision_notes = CASE
                    WHEN decision_notes IS NULL OR decision_notes = '' THEN ?
                    ELSE decision_notes || CHAR(10) || ?
                END,
                updated_at = ?
            WHERE id = ? AND status = ?
            """,
            (APPROVED, audit_note, audit_note, now, review_id, SUBMITTING),
        )
        if cursor.rowcount != 1:
            exists = conn.execute(
                "SELECT status FROM application_review_requests WHERE id = ?",
                (review_id,),
            ).fetchone()
            if not exists:
                raise ValueError(f"review request not found: {review_id}")
            raise ValueError(
                "review request can only be reopened from 'submitting'; "
                f"current status is {exists['status']!r}"
            )
        conn.commit()
    return get_review_request(review_id, db_path=db_path)


def list_review_requests(
    *,
    status: str = PENDING,
    limit: int = 20,
    db_path: Path | None = None,
) -> dict[str, Any]:
    with get_connection(db_path or _default_db_path()) as conn:
        rows = conn.execute(
            """
            SELECT r.*, j.company, j.title, j.url, j.match_score
            FROM application_review_requests r
            JOIN jobs j ON j.id = r.job_id
            WHERE r.status = ?
            ORDER BY r.updated_at DESC
            LIMIT ?
            """,
            (status, limit),
        ).fetchall()
    items = [_row_to_dict(row) for row in rows]
    return {"count": len(items), "items": items}
