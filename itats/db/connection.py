"""SQLite connection management with foreign keys, WAL mode, and read-only support."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from flask import current_app, g

SCHEMA_PATH = Path(__file__).resolve().with_name("schema.sql")


def open_connection(db_path: str | Path, *, readonly: bool = False) -> sqlite3.Connection:
    """Open a configured SQLite connection."""
    db_str = str(db_path)
    if readonly:
        if db_str == ":memory:":
            raise ValueError("Read-only URI mode requires a file-backed SQLite database.")
        resolved = Path(db_str).resolve()
        conn = sqlite3.connect(f"file:{resolved}?mode=ro", uri=True, timeout=5.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA query_only = ON;")
        return conn

    if db_str != ":memory:":
        Path(db_str).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_str, timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    if db_str != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL;")
    return conn


def get_db() -> sqlite3.Connection:
    """Return the request-scoped SQLite connection, creating it on first use."""
    db: sqlite3.Connection | None = getattr(g, "_database", None)
    if db is None:
        db = open_connection(current_app.config["DATABASE"])
        g._database = db
    return db


def close_db(e: BaseException | None = None) -> None:
    """Close the request-scoped SQLite connection at teardown."""
    db: sqlite3.Connection | None = getattr(g, "_database", None)
    if db is not None:
        db.close()
        g._database = None


def init_schema(conn: sqlite3.Connection) -> None:
    """Apply the normalized SQLite schema to a connection."""
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    conn.commit()


def fetch_one(
    conn: sqlite3.Connection,
    query: str,
    params: tuple[Any, ...] = (),
) -> dict[str, Any] | None:
    """Execute a query and return the first row as a dictionary, or None."""
    cur = conn.execute(query, params)
    row = cur.fetchone()
    cur.close()
    return dict(row) if row is not None else None


def fetch_all(
    conn: sqlite3.Connection,
    query: str,
    params: tuple[Any, ...] = (),
) -> list[dict[str, Any]]:
    """Execute a query and return all rows as dictionaries."""
    cur = conn.execute(query, params)
    rows = cur.fetchall()
    cur.close()
    return [dict(row) for row in rows]
