"""Database access functions for students and elective enrollments."""

from __future__ import annotations

import sqlite3
from typing import Any

from itats.db.connection import fetch_all, fetch_one


def get_by_roll_no(conn: sqlite3.Connection, roll_no: str) -> dict[str, Any] | None:
    """Fetch a student by unique roll number."""
    return fetch_one(
        conn,
        """
        SELECT id, roll_no, name, password_hash, department, year, device_name
        FROM students
        WHERE roll_no = ?
        """,
        (roll_no,),
    )


def get_by_id(conn: sqlite3.Connection, student_id: int) -> dict[str, Any] | None:
    """Fetch a student by primary key id."""
    return fetch_one(
        conn,
        """
        SELECT id, roll_no, name, password_hash, department, year, device_name
        FROM students
        WHERE id = ?
        """,
        (student_id,),
    )


def create_student(
    conn: sqlite3.Connection,
    *,
    roll_no: str,
    name: str,
    password_hash: str,
    department: str,
    year: str,
    device_name: str | None = None,
) -> int:
    """Create a new student account and return its id."""
    cur = conn.execute(
        """
        INSERT INTO students (roll_no, name, password_hash, department, year, device_name)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (roll_no, name, password_hash, department, year, device_name),
    )
    conn.commit()
    return int(cur.lastrowid)


def assign_electives(
    conn: sqlite3.Connection,
    student_id: int,
    department: str,
    year: str,
    subject_codes: list[str],
) -> None:
    """Enroll a student in one or more elective subjects for their department/year."""
    if not subject_codes:
        return
    placeholders = ", ".join("?" for _ in subject_codes)
    rows = fetch_all(
        conn,
        f"""
        SELECT id
        FROM subjects
        WHERE department = ? AND year = ? AND is_elective = 1 AND code IN ({placeholders})
        """,
        (department, year, *subject_codes),
    )
    if rows:
        conn.executemany(
            "INSERT OR IGNORE INTO student_electives (student_id, subject_id) VALUES (?, ?)",
            [(student_id, row["id"]) for row in rows],
        )
        conn.commit()


def update_device_name(conn: sqlite3.Connection, student_id: int, device_name: str) -> None:
    """Bind a student account to a device identifier."""
    conn.execute(
        """
        UPDATE students
        SET device_name = ?, updated_at = datetime('now')
        WHERE id = ?
        """,
        (device_name, student_id),
    )
    conn.commit()


def clear_device_name(conn: sqlite3.Connection, roll_no: str) -> bool:
    """Clear the bound device identifier for a student."""
    cur = conn.execute(
        """
        UPDATE students
        SET device_name = NULL, updated_at = datetime('now')
        WHERE roll_no = ?
        """,
        (roll_no,),
    )
    conn.commit()
    return cur.rowcount > 0


def list_student_ids_for_lecture(
    conn: sqlite3.Connection,
    *,
    department: str,
    year: str,
    subject_code: str,
) -> list[int]:
    """Return enrolled student IDs for a core or elective subject."""
    subject = fetch_one(
        conn,
        """
        SELECT id, is_elective
        FROM subjects
        WHERE department = ? AND year = ? AND code = ?
        """,
        (department, year, subject_code),
    )
    if subject is None:
        return []

    if subject["is_elective"]:
        rows = fetch_all(
            conn,
            """
            SELECT s.id
            FROM students s
            JOIN student_electives se ON se.student_id = s.id
            WHERE s.department = ? AND s.year = ? AND se.subject_id = ?
            ORDER BY s.roll_no
            """,
            (department, year, subject["id"]),
        )
    else:
        rows = fetch_all(
            conn,
            """
            SELECT id
            FROM students
            WHERE department = ? AND year = ?
            ORDER BY roll_no
            """,
            (department, year),
        )
    return [int(row["id"]) for row in rows]


def list_roll_nos_by_dept_year(
    conn: sqlite3.Connection,
    department: str,
    year: str,
) -> list[str]:
    """Return ordered roll numbers for a department and year."""
    rows = fetch_all(
        conn,
        "SELECT roll_no FROM students WHERE department = ? AND year = ? ORDER BY roll_no",
        (department, year),
    )
    return [row["roll_no"] for row in rows]


def clear_all_students(conn: sqlite3.Connection) -> int:
    """Delete all students (cascades to student_electives and attendance_records)."""
    cur = conn.execute("DELETE FROM students")
    conn.commit()
    return cur.rowcount
