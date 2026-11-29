"""Idempotent reference data seeding (departments, subjects, timetables)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from itats.utils.constants import DEPARTMENT_NAMES, SUBJECT_CATALOG

TIMETABLES_SEED_PATH = Path(__file__).resolve().with_name("timetables_seed.json")


def seed_reference_data(conn: sqlite3.Connection) -> dict[str, int]:
    """Seed departments, subjects, and timetable schedules idempotently."""
    dept_rows = [(code, name) for code, name in DEPARTMENT_NAMES.items()]
    conn.executemany(
        "INSERT OR IGNORE INTO departments (code, name) VALUES (?, ?)",
        dept_rows,
    )

    subject_rows = [
        (dept, year, code, int(is_elective)) for dept, year, code, is_elective in SUBJECT_CATALOG
    ]
    conn.executemany(
        """
        INSERT OR IGNORE INTO subjects (department, year, code, is_elective)
        VALUES (?, ?, ?, ?)
        """,
        subject_rows,
    )

    timetable_entries = json.loads(TIMETABLES_SEED_PATH.read_text(encoding="utf-8"))
    tt_rows = [
        (
            entry["department"],
            entry["year"],
            entry["day"],
            entry["time_slot"],
            entry["subject"],
            entry["instructor"],
            entry["room"],
        )
        for entry in timetable_entries
    ]
    conn.executemany(
        """
        INSERT OR IGNORE INTO timetables
            (department, year, day, time_slot, subject, instructor, room)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        tt_rows,
    )

    conn.commit()
    return {
        "departments": len(dept_rows),
        "subjects": len(subject_rows),
        "timetables": len(tt_rows),
    }
