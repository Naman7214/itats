"""Migrate legacy ITATS SQLite DB to the normalized v2 schema.

Preserves teachers (hashing plaintext passwords) and timetables while
clearing all student records, attendance records, and legacy QR keys.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
import tempfile
from pathlib import Path

from werkzeug.security import generate_password_hash

from itats.db.connection import init_schema, open_connection
from itats.db.seed import seed_reference_data

LEGACY_TIMETABLE_TABLES: tuple[tuple[str, str, str], ...] = (
    ("IT", "SE", "IT_SE_TT"),
    ("IT", "TE", "IT_TE_TT"),
    ("IT", "BE", "IT_BE_TT"),
    ("Electrical", "SE", "Elec_SE_TT"),
    ("Electrical", "TE", "Elec_TE_TT"),
    ("Electrical", "BE", "Elec_BE_TT"),
    ("AInDS", "SE", "AInDS_SE_TT"),
    ("AInDS", "TE", "AInDS_TE_TT"),
)


def _table_exists(conn: sqlite3.Connection, table_name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table_name,),
    ).fetchone()
    return row is not None


def migrate_database(source_path: Path, target_path: Path) -> dict[str, int]:
    """Build a fresh normalized SQLite DB at target_path from legacy source_path."""
    if not source_path.exists():
        raise FileNotFoundError(f"Legacy database not found: {source_path}")

    src_conn = sqlite3.connect(str(source_path))
    src_conn.row_factory = sqlite3.Row

    target_dir = target_path.parent
    target_dir.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix="itats_migrated_", suffix=".db", dir=str(target_dir))
    os.close(fd)
    tmp_path = Path(tmp_name)

    try:
        dst_conn = open_connection(tmp_path)
        try:
            init_schema(dst_conn)
            counts = seed_reference_data(dst_conn)

            # Migrate timetables from legacy tables if present (idempotent over seed)
            migrated_tt = 0
            for dept, year, table_name in LEGACY_TIMETABLE_TABLES:
                if not _table_exists(src_conn, table_name):
                    continue
                rows = src_conn.execute(
                    f"SELECT day, time_slot, subject, instructor, room FROM {table_name}"
                ).fetchall()
                dst_conn.executemany(
                    """
                    INSERT OR IGNORE INTO timetables
                        (department, year, day, time_slot, subject, instructor, room)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            dept,
                            year,
                            r["day"],
                            r["time_slot"],
                            r["subject"],
                            r["instructor"],
                            r["room"],
                        )
                        for r in rows
                    ],
                )
                migrated_tt += len(rows)

            # Migrate teachers (Admins) with salted password hashes
            migrated_teachers = 0
            if _table_exists(src_conn, "Admins"):
                admins = src_conn.execute(
                    "SELECT Username, Password, Div, Dept, Class, teacher_id, Acronym FROM Admins"
                ).fetchall()
                teacher_rows = []
                for admin in admins:
                    username = (admin["Username"] or "").strip()
                    password = admin["Password"] or ""
                    dept = admin["Dept"] if admin["Dept"] in ("IT", "AInDS", "Electrical") else None
                    is_super = 1 if (username == "super" or dept is None) else 0
                    teacher_rows.append(
                        (
                            admin["teacher_id"],
                            username,
                            generate_password_hash(password),
                            dept,
                            admin["Acronym"],
                            admin["Class"],
                            admin["Div"],
                            is_super,
                        )
                    )
                dst_conn.executemany(
                    """
                    INSERT INTO teachers
                        (teacher_code, username, password_hash, department, acronym,
                         class_name, division, is_super_admin)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    teacher_rows,
                )
                migrated_teachers = len(teacher_rows)

            # Explicitly keep students, student_electives, lecture_sessions,
            # attendance_records, and qr_tokens cleared empty.
            dst_conn.commit()
        finally:
            dst_conn.close()

        # Remove leftover WAL/SHM files for target before atomic replace
        for suffix in ("-wal", "-shm"):
            sidecar = Path(f"{target_path}{suffix}")
            if sidecar.exists():
                sidecar.unlink()
            tmp_sidecar = Path(f"{tmp_path}{suffix}")
            if tmp_sidecar.exists():
                tmp_sidecar.unlink()

        os.replace(tmp_path, target_path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise
    finally:
        src_conn.close()

    return {
        **counts,
        "migrated_timetables": migrated_tt,
        "teachers": migrated_teachers,
        "students": 0,
        "attendance_records": 0,
        "qr_tokens": 0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrate legacy ITATS DB to v2 schema.")
    parser.add_argument("--source", type=Path, default=Path("students.db"))
    parser.add_argument("--target", type=Path, default=Path("students.db"))
    args = parser.parse_args()

    result = migrate_database(args.source, args.target)
    print("Migration complete:", result)


if __name__ == "__main__":
    main()
