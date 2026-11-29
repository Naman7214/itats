"""Authentication, registration, device binding, and password management."""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from typing import Any

from werkzeug.security import check_password_hash, generate_password_hash

from itats.repositories import student_repo, teacher_repo
from itats.utils.constants import DEPARTMENTS, LEGACY_BLOCKED_USER_AGENTS, YEARS

_USER_AGENT_PAREN_RE = re.compile(r"\(([^)]+)\)")
_ROLL_PREFIX_MAP: dict[str, tuple[str, str]] = {
    "SI": ("IT", "SE"),
    "TI": ("IT", "TE"),
    "BI": ("IT", "BE"),
    "SA": ("AInDS", "SE"),
    "TA": ("AInDS", "TE"),
    "BA": ("AInDS", "BE"),
    "SE": ("Electrical", "SE"),
    "TE": ("Electrical", "TE"),
    "BE": ("Electrical", "BE"),
}


@dataclass(frozen=True)
class AuthResult:
    """Outcome of an authentication or registration operation."""

    ok: bool
    user: dict[str, Any] | None = None
    device_name: str | None = None
    error: str | None = None


def extract_device_identifier(user_agent: str | None) -> str:
    """Safely extract a normalized device descriptor from a User-Agent header."""
    if not user_agent or not user_agent.strip():
        return "Unknown"
    match = _USER_AGENT_PAREN_RE.search(user_agent)
    if match:
        return match.group(1).strip() or "Unknown"
    return user_agent.strip()[:120]


def infer_department_and_year(
    roll_no: str,
    department: str | None = None,
    year: str | None = None,
) -> tuple[str, str]:
    """Resolve department and year from explicit inputs or roll number prefix."""
    resolved_dept = department if department in DEPARTMENTS else None
    resolved_year = year if year in YEARS else None
    if resolved_dept and resolved_year:
        return resolved_dept, resolved_year

    prefix = roll_no.strip().upper()[:2]
    inferred_dept, inferred_year = _ROLL_PREFIX_MAP.get(prefix, ("IT", "TE"))
    return resolved_dept or inferred_dept, resolved_year or inferred_year


def authenticate_student(
    conn: sqlite3.Connection,
    *,
    roll_no: str,
    password: str,
    user_agent: str | None,
    enforce_device_binding: bool = True,
    legacy_opera_check: bool = False,
) -> AuthResult:
    """Verify student credentials and enforce single-device binding."""
    normalized_roll = roll_no.strip().upper()
    if not normalized_roll or not password:
        return AuthResult(ok=False, error="Invalid roll number or password")

    student = student_repo.get_by_roll_no(conn, normalized_roll)
    if student is None or not check_password_hash(student["password_hash"], password):
        return AuthResult(ok=False, error="Invalid roll number or password")

    device_name = extract_device_identifier(user_agent)
    bound_device = student["device_name"]

    if bound_device:
        if enforce_device_binding and bound_device != device_name:
            return AuthResult(
                ok=False,
                error="Device mismatch. Please log in from the registered device.",
            )
    else:
        if legacy_opera_check and device_name in LEGACY_BLOCKED_USER_AGENTS:
            return AuthResult(
                ok=False,
                error="Please Login using Opera Browser Only and Not any other browser",
            )
        student_repo.update_device_name(conn, student["id"], device_name)

    return AuthResult(ok=True, user=student, device_name=device_name)


def register_student(
    conn: sqlite3.Connection,
    *,
    roll_no: str,
    name: str,
    password: str,
    confirm_password: str,
    department: str | None = None,
    year: str | None = None,
    electives: list[str] | None = None,
) -> AuthResult:
    """Validate and register a new student account with a salted password hash."""
    normalized_roll = roll_no.strip().upper()
    cleaned_name = name.strip().upper()

    if not normalized_roll or not cleaned_name:
        return AuthResult(ok=False, error="Roll number and name are required.")
    if password != confirm_password:
        return AuthResult(ok=False, error="Passwords do not match.")
    if len(password) < 6:
        return AuthResult(ok=False, error="Password must be at least 6 characters long.")
    if student_repo.get_by_roll_no(conn, normalized_roll) is not None:
        return AuthResult(ok=False, error="Roll number is already registered.")

    resolved_dept, resolved_year = infer_department_and_year(normalized_roll, department, year)
    student_id = student_repo.create_student(
        conn,
        roll_no=normalized_roll,
        name=cleaned_name,
        password_hash=generate_password_hash(password),
        department=resolved_dept,
        year=resolved_year,
    )
    if electives:
        student_repo.assign_electives(conn, student_id, resolved_dept, resolved_year, electives)
    student = student_repo.get_by_id(conn, student_id)
    return AuthResult(ok=True, user=student)


def authenticate_teacher(
    conn: sqlite3.Connection,
    *,
    username: str,
    password: str,
) -> AuthResult:
    """Verify teacher/admin credentials against stored password hash."""
    cleaned_username = username.strip()
    if not cleaned_username or not password:
        return AuthResult(ok=False, error="Invalid username or password")

    teacher = teacher_repo.get_by_username(conn, cleaned_username)
    if teacher is None or not check_password_hash(teacher["password_hash"], password):
        return AuthResult(ok=False, error="Invalid username or password")

    return AuthResult(ok=True, user=teacher)


def reset_teacher_password(
    conn: sqlite3.Connection,
    *,
    teacher_id: int,
    new_password: str,
    confirm_password: str,
) -> tuple[bool, str]:
    """Validate and update an authenticated teacher's password hash."""
    if not new_password or new_password != confirm_password:
        return False, "Passwords do not match!"
    if len(new_password) < 6:
        return False, "Password must be at least 6 characters long!"

    updated = teacher_repo.update_password_hash(
        conn,
        teacher_id,
        generate_password_hash(new_password),
    )
    if not updated:
        return False, "Teacher account not found."
    return True, "Password successfully updated!"
