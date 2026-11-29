"""Database access functions for teachers/admins."""

from __future__ import annotations

import sqlite3
from typing import Any

from itats.db.connection import fetch_one


def get_by_username(conn: sqlite3.Connection, username: str) -> dict[str, Any] | None:
    """Fetch a teacher row by unique username."""
    return fetch_one(
        conn,
        """
        SELECT id, teacher_code, username, password_hash, department,
               acronym, class_name, division, is_super_admin
        FROM teachers
        WHERE username = ?
        """,
        (username,),
    )


def get_by_id(conn: sqlite3.Connection, teacher_id: int) -> dict[str, Any] | None:
    """Fetch a teacher row by primary key id."""
    return fetch_one(
        conn,
        """
        SELECT id, teacher_code, username, password_hash, department,
               acronym, class_name, division, is_super_admin
        FROM teachers
        WHERE id = ?
        """,
        (teacher_id,),
    )


def get_by_acronym_and_department(
    conn: sqlite3.Connection,
    acronym: str,
    department: str,
) -> dict[str, Any] | None:
    """Fetch a teacher row matching an acronym within a department."""
    return fetch_one(
        conn,
        """
        SELECT id, teacher_code, username, department, acronym
        FROM teachers
        WHERE acronym = ? AND department = ?
        """,
        (acronym, department),
    )


def create_teacher(
    conn: sqlite3.Connection,
    *,
    username: str,
    password_hash: str,
    department: str | None = None,
    teacher_code: int | None = None,
    acronym: str | None = None,
    class_name: str | None = None,
    division: str | None = None,
    is_super_admin: bool = False,
) -> int:
    """Insert a new teacher/admin record and return its id."""
    cur = conn.execute(
        """
        INSERT INTO teachers
            (teacher_code, username, password_hash, department, acronym,
             class_name, division, is_super_admin)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            teacher_code,
            username,
            password_hash,
            department,
            acronym,
            class_name,
            division,
            int(is_super_admin),
        ),
    )
    conn.commit()
    return int(cur.lastrowid)


def update_password_hash(conn: sqlite3.Connection, teacher_id: int, password_hash: str) -> bool:
    """Update a teacher's password hash."""
    cur = conn.execute(
        """
        UPDATE teachers
        SET password_hash = ?, updated_at = datetime('now')
        WHERE id = ?
        """,
        (password_hash, teacher_id),
    )
    conn.commit()
    return cur.rowcount > 0
