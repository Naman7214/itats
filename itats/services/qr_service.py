"""QR lecture session creation, signed token rotation, and scan verification."""

from __future__ import annotations

import base64
import hashlib
import io
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import qrcode
from itsdangerous import BadSignature, URLSafeSerializer

from itats.repositories import attendance_repo, student_repo, teacher_repo
from itats.utils.constants import DEPARTMENTS, YEARS

_QR_SERIALIZER_SALT = "itats-qr-token-v2"


@dataclass(frozen=True)
class LectureCreationResult:
    """Result of initializing a lecture session and its first QR code."""

    ok: bool
    session_id: int | None = None
    qr_data: str | None = None
    qr_image_base64: str | None = None
    error: str | None = None


def _hash_nonce(nonce: str) -> str:
    return hashlib.sha256(nonce.encode("utf-8")).hexdigest()


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _serializer(secret_key: str) -> URLSafeSerializer:
    return URLSafeSerializer(secret_key, salt=_QR_SERIALIZER_SALT)


def render_qr_png_bytes(qr_payload: str) -> bytes:
    """Render a QR code PNG image to raw bytes."""
    img = qrcode.make(qr_payload)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def render_qr_base64(qr_payload: str) -> str:
    """Render a QR code PNG image as a UTF-8 base64 string."""
    return base64.b64encode(render_qr_png_bytes(qr_payload)).decode("utf-8")


def rotate_qr_token(
    conn: sqlite3.Connection,
    *,
    session_id: int,
    secret_key: str,
    ttl_seconds: int = 30,
) -> tuple[str, str]:
    """Issue a new short-lived signed QR token for an active lecture session."""
    session_row = attendance_repo.get_session_by_id(conn, session_id)
    if session_row is None:
        raise ValueError("Active lecture session not found.")

    now = _utc_now()
    expires_at = now + timedelta(seconds=ttl_seconds)
    nonce = secrets.token_urlsafe(24)
    token_hash = _hash_nonce(nonce)

    attendance_repo.create_qr_token(
        conn,
        session_id=session_id,
        token_hash=token_hash,
        expires_at=expires_at.isoformat(),
        now_iso=now.isoformat(),
    )

    payload = _serializer(secret_key).dumps({"sid": session_id, "n": nonce})
    return payload, render_qr_base64(payload)


def create_lecture_qr(
    conn: sqlite3.Connection,
    *,
    department: str | None,
    year: str,
    subject_code: str,
    lecture_date: str,
    time_slot: str,
    teacher_id: int,
    instructor_acronym: str | None,
    secret_key: str,
    ttl_seconds: int = 30,
) -> LectureCreationResult:
    """Validate lecture metadata, initialize attendance rows, and generate a QR code."""
    if department not in DEPARTMENTS:
        return LectureCreationResult(
            ok=False,
            error="Your account is not assigned to an academic department.",
        )
    if year not in YEARS:
        return LectureCreationResult(ok=False, error="Invalid academic year selected.")

    cleaned_subject = subject_code.strip()
    cleaned_slot = time_slot.strip()
    cleaned_date = lecture_date.strip()
    try:
        datetime.strptime(cleaned_date, "%Y-%m-%d")
    except ValueError:
        return LectureCreationResult(ok=False, error="Invalid date format. Expected YYYY-MM-DD.")

    if not cleaned_slot:
        return LectureCreationResult(ok=False, error="Time slot is required.")

    subject = attendance_repo.get_subject(conn, department, year, cleaned_subject)
    if subject is None:
        return LectureCreationResult(ok=False, error="Invalid subject for the given year.")

    if attendance_repo.session_exists(
        conn,
        department=department,
        year=year,
        subject_code=cleaned_subject,
        lecture_date=cleaned_date,
        time_slot=cleaned_slot,
    ):
        return LectureCreationResult(
            ok=False,
            error="QR code generation failed. Records already exist for the selected data.",
        )

    is_assigned = False
    if instructor_acronym and instructor_acronym.strip() not in {"", "None", "null"}:
        assigned = teacher_repo.get_by_acronym_and_department(
            conn,
            instructor_acronym.strip(),
            department,
        )
        if assigned is not None and assigned["id"] == teacher_id:
            is_assigned = True

    student_ids = student_repo.list_student_ids_for_lecture(
        conn,
        department=department,
        year=year,
        subject_code=cleaned_subject,
    )
    qr_generated_at = datetime.now().strftime("%H:%M:%S")

    try:
        session_id = attendance_repo.create_lecture_session_with_records(
            conn,
            department=department,
            year=year,
            subject_code=cleaned_subject,
            lecture_date=cleaned_date,
            time_slot=cleaned_slot,
            teacher_id=teacher_id,
            is_assigned_teacher=is_assigned,
            qr_generated_at=qr_generated_at,
            student_ids=student_ids,
        )
    except sqlite3.IntegrityError:
        return LectureCreationResult(
            ok=False,
            error="QR code generation failed. Records already exist for the selected data.",
        )

    payload, qr_image_b64 = rotate_qr_token(
        conn,
        session_id=session_id,
        secret_key=secret_key,
        ttl_seconds=ttl_seconds,
    )
    return LectureCreationResult(
        ok=True,
        session_id=session_id,
        qr_data=payload,
        qr_image_base64=qr_image_b64,
    )


def process_scanned_qr(
    conn: sqlite3.Connection,
    *,
    qr_payload: str | None,
    student_id: int,
    secret_key: str,
) -> tuple[bool, dict[str, Any]]:
    """Validate a scanned QR payload and mark the authenticated student present."""
    if not qr_payload or not isinstance(qr_payload, str):
        return False, {"error": "Invalid QR code format, key, or session ID"}

    try:
        data = _serializer(secret_key).loads(qr_payload)
    except BadSignature:
        return False, {"error": "Invalid QR code format, key, or session ID"}

    session_id = data.get("sid") if isinstance(data, dict) else None
    nonce = data.get("n") if isinstance(data, dict) else None
    if not isinstance(session_id, int) or not isinstance(nonce, str) or not nonce:
        return False, {"error": "Invalid QR code format, key, or session ID"}

    now_iso = _utc_now().isoformat()
    if not attendance_repo.is_valid_qr_token(
        conn,
        session_id=session_id,
        token_hash=_hash_nonce(nonce),
        now_iso=now_iso,
    ):
        return False, {"error": "QR code has expired or is invalid"}

    scanned_at = datetime.now().strftime("%I:%M:%S %p")
    outcome = attendance_repo.mark_student_present(
        conn,
        session_id=session_id,
        student_id=student_id,
        scanned_at=scanned_at,
    )
    if outcome == "not_enrolled":
        return False, {"error": "Student is not enrolled in this lecture session"}

    return True, {"message": "QR code processed successfully"}
