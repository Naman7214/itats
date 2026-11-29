"""Database access functions for lecture sessions, QR tokens, and attendance."""

from __future__ import annotations

import sqlite3
from typing import Any

from itats.db.connection import fetch_all, fetch_one


def get_subject(
    conn: sqlite3.Connection,
    department: str,
    year: str,
    subject_code: str,
) -> dict[str, Any] | None:
    """Look up a subject in the catalog for a department and year."""
    return fetch_one(
        conn,
        """
        SELECT id, department, year, code, is_elective
        FROM subjects
        WHERE department = ? AND year = ? AND code = ?
        """,
        (department, year, subject_code),
    )


def session_exists(
    conn: sqlite3.Connection,
    *,
    department: str,
    year: str,
    subject_code: str,
    lecture_date: str,
    time_slot: str,
) -> bool:
    """Check whether a lecture session already exists."""
    row = fetch_one(
        conn,
        """
        SELECT 1 AS found
        FROM lecture_sessions
        WHERE department = ?
          AND year = ?
          AND subject_code = ?
          AND lecture_date = ?
          AND time_slot = ?
        """,
        (department, year, subject_code, lecture_date, time_slot),
    )
    return row is not None


def create_lecture_session_with_records(
    conn: sqlite3.Connection,
    *,
    department: str,
    year: str,
    subject_code: str,
    lecture_date: str,
    time_slot: str,
    teacher_id: int,
    is_assigned_teacher: bool,
    qr_generated_at: str,
    student_ids: list[int],
) -> int:
    """Create a lecture session and initialize absent records in one transaction."""
    with conn:
        cur = conn.execute(
            """
            INSERT INTO lecture_sessions
                (department, year, subject_code, lecture_date, time_slot,
                 teacher_id, is_assigned_teacher, qr_generated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                department,
                year,
                subject_code,
                lecture_date,
                time_slot,
                teacher_id,
                int(is_assigned_teacher),
                qr_generated_at,
            ),
        )
        session_id = int(cur.lastrowid)
        if student_ids:
            conn.executemany(
                """
                INSERT INTO attendance_records (session_id, student_id, present)
                VALUES (?, ?, 0)
                """,
                [(session_id, student_id) for student_id in student_ids],
            )
    return session_id


def get_session_by_id(conn: sqlite3.Connection, session_id: int) -> dict[str, Any] | None:
    """Fetch lecture session metadata by id."""
    return fetch_one(
        conn,
        """
        SELECT id, department, year, subject_code, lecture_date, time_slot,
               teacher_id, is_assigned_teacher, qr_generated_at
        FROM lecture_sessions
        WHERE id = ?
        """,
        (session_id,),
    )


def create_qr_token(
    conn: sqlite3.Connection,
    *,
    session_id: int,
    token_hash: str,
    expires_at: str,
    now_iso: str,
) -> None:
    """Prune expired QR tokens for a session and store the new token hash."""
    with conn:
        conn.execute(
            "DELETE FROM qr_tokens WHERE session_id = ? AND expires_at < ?",
            (session_id, now_iso),
        )
        conn.execute(
            """
            INSERT INTO qr_tokens (session_id, token_hash, expires_at)
            VALUES (?, ?, ?)
            """,
            (session_id, token_hash, expires_at),
        )


def is_valid_qr_token(
    conn: sqlite3.Connection,
    *,
    session_id: int,
    token_hash: str,
    now_iso: str,
) -> bool:
    """Verify whether a QR token hash is active and unexpired for the session."""
    row = fetch_one(
        conn,
        """
        SELECT 1 AS valid
        FROM qr_tokens
        WHERE session_id = ? AND token_hash = ? AND expires_at >= ?
        """,
        (session_id, token_hash, now_iso),
    )
    return row is not None


def mark_student_present(
    conn: sqlite3.Connection,
    *,
    session_id: int,
    student_id: int,
    scanned_at: str,
) -> str:
    """Mark an enrolled student present for a lecture session.

    Returns 'marked', 'already_marked', or 'not_enrolled'.
    """
    record = fetch_one(
        conn,
        """
        SELECT id, present
        FROM attendance_records
        WHERE session_id = ? AND student_id = ?
        """,
        (session_id, student_id),
    )
    if record is None:
        return "not_enrolled"
    if record["present"] == 1:
        return "already_marked"

    conn.execute(
        """
        UPDATE attendance_records
        SET present = 1, scanned_at = ?
        WHERE id = ? AND present = 0
        """,
        (scanned_at, record["id"]),
    )
    conn.commit()
    return "marked"


def get_records_for_dashboard(
    conn: sqlite3.Connection,
    *,
    department: str,
    year: str,
    subject_code: str,
    lecture_date: str,
    time_slot: str,
) -> list[dict[str, Any]]:
    """Return attendance rows aliased for teacher_dashboard.html compatibility."""
    return fetch_all(
        conn,
        """
        SELECT
            s.roll_no AS rollno,
            s.name AS stdname,
            ls.subject_code AS subject,
            ls.lecture_date AS date,
            ls.time_slot AS time,
            COALESCE(ar.scanned_at, '') AS TOS,
            ar.present AS attendance,
            ls.qr_generated_at AS QR_time,
            ls.is_assigned_teacher AS Flag
        FROM lecture_sessions ls
        JOIN attendance_records ar ON ar.session_id = ls.id
        JOIN students s ON s.id = ar.student_id
        WHERE ls.department = ?
          AND ls.year = ?
          AND ls.subject_code = ?
          AND ls.lecture_date = ?
          AND ls.time_slot = ?
        ORDER BY s.roll_no
        """,
        (department, year, subject_code, lecture_date, time_slot),
    )


def mark_present_by_teacher(
    conn: sqlite3.Connection,
    *,
    department: str,
    roll_no: str,
    subject_code: str,
    lecture_date: str,
    time_slot: str,
    teacher_id: int,
    scanned_at: str,
) -> str:
    """Allow an admin/teacher to mark an absent student present.

    Returns 'updated', 'already_present', or 'not_found'.
    """
    row = fetch_one(
        conn,
        """
        SELECT ar.id, ar.present
        FROM attendance_records ar
        JOIN lecture_sessions ls ON ls.id = ar.session_id
        JOIN students s ON s.id = ar.student_id
        WHERE ls.department = ?
          AND s.roll_no = ?
          AND ls.subject_code = ?
          AND ls.lecture_date = ?
          AND ls.time_slot = ?
        """,
        (department, roll_no, subject_code, lecture_date, time_slot),
    )
    if row is None:
        return "not_found"
    if row["present"] == 1:
        return "already_present"

    conn.execute(
        """
        UPDATE attendance_records
        SET present = 1, scanned_at = ?, marked_by_teacher_id = ?
        WHERE id = ? AND present = 0
        """,
        (scanned_at, teacher_id, row["id"]),
    )
    conn.commit()
    return "updated"


def get_daily_subject_summary(
    conn: sqlite3.Connection,
    *,
    department: str,
    year: str,
    lecture_date: str,
) -> list[dict[str, Any]]:
    """Aggregate present/absent counts per subject and time slot for one date."""
    return fetch_all(
        conn,
        """
        SELECT
            ls.subject_code,
            ls.time_slot,
            COALESCE(SUM(CASE WHEN ar.present = 1 THEN 1 ELSE 0 END), 0) AS present_count,
            COALESCE(SUM(CASE WHEN ar.present = 0 THEN 1 ELSE 0 END), 0) AS absent_count
        FROM lecture_sessions ls
        LEFT JOIN attendance_records ar ON ar.session_id = ls.id
        WHERE ls.department = ?
          AND ls.year = ?
          AND ls.lecture_date = ?
        GROUP BY ls.id, ls.subject_code, ls.time_slot
        ORDER BY ls.subject_code, ls.time_slot
        """,
        (department, year, lecture_date),
    )


def get_student_summary_range(
    conn: sqlite3.Connection,
    *,
    department: str,
    year: str,
    start_date: str,
    end_date: str,
) -> tuple[dict[str, int], list[dict[str, Any]]]:
    """Return total lectures per subject and attended counts per student in range."""
    total_rows = fetch_all(
        conn,
        """
        SELECT
            subject_code,
            COUNT(DISTINCT lecture_date || '|' || time_slot) AS total_lectures
        FROM lecture_sessions
        WHERE department = ?
          AND year = ?
          AND lecture_date BETWEEN ? AND ?
        GROUP BY subject_code
        ORDER BY subject_code
        """,
        (department, year, start_date, end_date),
    )
    total_lectures = {row["subject_code"]: int(row["total_lectures"]) for row in total_rows}

    attended_rows = fetch_all(
        conn,
        """
        SELECT
            s.roll_no,
            ls.subject_code,
            SUM(CASE WHEN ar.present = 1 THEN 1 ELSE 0 END) AS lectures_attended
        FROM attendance_records ar
        JOIN lecture_sessions ls ON ls.id = ar.session_id
        JOIN students s ON s.id = ar.student_id
        WHERE ls.department = ?
          AND ls.year = ?
          AND ls.lecture_date BETWEEN ? AND ?
        GROUP BY s.roll_no, ls.subject_code
        """,
        (department, year, start_date, end_date),
    )
    return total_lectures, attended_rows


def get_weekly_attendance_by_date(
    conn: sqlite3.Connection,
    *,
    department: str,
    start_date: str,
    end_date: str,
) -> list[dict[str, Any]]:
    """Aggregate total and present attendance records per date in a week."""
    return fetch_all(
        conn,
        """
        SELECT
            ls.lecture_date,
            COUNT(ar.id) AS total_count,
            COALESCE(SUM(CASE WHEN ar.present = 1 THEN 1 ELSE 0 END), 0) AS present_count
        FROM lecture_sessions ls
        JOIN attendance_records ar ON ar.session_id = ls.id
        WHERE ls.department = ?
          AND ls.lecture_date BETWEEN ? AND ?
        GROUP BY ls.lecture_date
        ORDER BY ls.lecture_date
        """,
        (department, start_date, end_date),
    )
