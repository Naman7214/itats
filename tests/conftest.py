"""Shared pytest fixtures for isolated ITATS backend tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from werkzeug.security import generate_password_hash

from itats import create_app
from itats.db import open_connection
from itats.repositories import student_repo, teacher_repo


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    """Return an isolated temporary SQLite database path."""
    return tmp_path / "test_students.db"


@pytest.fixture()
def app(db_path: Path):
    """Create a Flask application configured with an isolated temporary DB."""
    application = create_app(
        {
            "TESTING": True,
            "DATABASE": str(db_path),
            "SECRET_KEY": "test-secret-key",
            "GEMINI_API_KEY": "",
            "QR_TOKEN_TTL_SECONDS": 30,
            "ENFORCE_DEVICE_BINDING": True,
            "LEGACY_OPERA_CHECK": False,
        }
    )

    conn = open_connection(db_path)
    try:
        teacher_repo.create_teacher(
            conn,
            username="Nikhil",
            password_hash=generate_password_hash("NikhilIT"),
            department="IT",
            acronym="NSD",
            teacher_code=825,
        )
        teacher_repo.create_teacher(
            conn,
            username="Anagha",
            password_hash=generate_password_hash("AnaghaEL"),
            department="Electrical",
            acronym="ARS",
            teacher_code=665,
        )
        teacher_repo.create_teacher(
            conn,
            username="super",
            password_hash=generate_password_hash("super@123"),
            department=None,
            acronym="SUP",
            teacher_code=999,
            is_super_admin=True,
        )

        # Seed test students across IT TE and IT BE (with electives)
        ti01 = student_repo.create_student(
            conn,
            roll_no="TI01",
            name="STUDENT ONE",
            password_hash=generate_password_hash("pass123"),
            department="IT",
            year="TE",
        )
        student_repo.assign_electives(conn, ti01, "IT", "TE", ["CC"])

        ti02 = student_repo.create_student(
            conn,
            roll_no="TI02",
            name="STUDENT TWO",
            password_hash=generate_password_hash("pass123"),
            department="IT",
            year="TE",
        )
        student_repo.assign_electives(conn, ti02, "IT", "TE", ["CS"])

        bi01 = student_repo.create_student(
            conn,
            roll_no="BI01",
            name="BE STUDENT",
            password_hash=generate_password_hash("pass123"),
            department="IT",
            year="BE",
        )
        student_repo.assign_electives(conn, bi01, "IT", "BE", ["NLP", "BAI"])
    finally:
        conn.close()

    return application


@pytest.fixture()
def client(app):
    """Unauthenticated Flask test client."""
    return app.test_client()


@pytest.fixture()
def admin_client(app):
    """Authenticated IT teacher test client."""
    client = app.test_client()
    resp = client.post(
        "/admin_login",
        data={"username": "Nikhil", "password": "NikhilIT"},
        follow_redirects=False,
    )
    assert resp.status_code == 302
    return client


@pytest.fixture()
def student_client(app):
    """Authenticated IT TE student (TI01) test client."""
    client = app.test_client()
    resp = client.post(
        "/login",
        data={"roll_no": "TI01", "password": "pass123"},
        headers={"User-Agent": "Mozilla/5.0 (Linux; Android 13; Pixel 7)"},
        follow_redirects=False,
    )
    assert resp.status_code == 302
    return client
