"""Database access functions for normalized class timetables."""

from __future__ import annotations

import sqlite3
from typing import Any

from itats.db.connection import fetch_all


def get_schedule(
    conn: sqlite3.Connection,
    department: str,
    year: str,
) -> list[dict[str, Any]]:
    """Return timetable entries for a department and year."""
    return fetch_all(
        conn,
        """
        SELECT id, day, time_slot, subject, instructor, room
        FROM timetables
        WHERE department = ? AND year = ?
        ORDER BY day, time_slot
        """,
        (department, year),
    )
