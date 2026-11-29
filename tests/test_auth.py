"""Authentication, password hashing, device binding, and access control tests."""

from __future__ import annotations

from itats.db import open_connection
from itats.repositories import student_repo, teacher_repo


def test_passwords_are_hashed_in_database(app, db_path):
    conn = open_connection(db_path)
    try:
        teacher = teacher_repo.get_by_username(conn, "Nikhil")
        student = student_repo.get_by_roll_no(conn, "TI01")
    finally:
        conn.close()

    assert teacher is not None and teacher["password_hash"] != "NikhilIT"
    assert student is not None and student["password_hash"] != "pass123"


def test_student_register_and_login_device_binding(app, client):
    # Register a new student
    reg = client.post(
        "/register",
        data={
            "roll_no": "TI99",
            "name": "New Student",
            "password": "secret99",
            "confirm_password": "secret99",
        },
        follow_redirects=False,
    )
    assert reg.status_code == 302
    assert "/login" in reg.headers["Location"]

    # First login binds device
    ua_pixel = "Mozilla/5.0 (Linux; Android 14; Pixel 8)"
    ok1 = client.post(
        "/login",
        data={"roll_no": "ti99", "password": "secret99"},
        headers={"User-Agent": ua_pixel},
        follow_redirects=False,
    )
    assert ok1.status_code == 302
    assert "/qr_scanner" in ok1.headers["Location"]

    # Second login from a different device is rejected
    client2 = app.test_client()
    mismatch = client2.post(
        "/login",
        data={"roll_no": "TI99", "password": "secret99"},
        headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0)"},
    )
    assert mismatch.status_code == 200
    assert b"Device mismatch" in mismatch.data

    # Same device succeeds
    ok2 = client2.post(
        "/login",
        data={"roll_no": "TI99", "password": "secret99"},
        headers={"User-Agent": ua_pixel},
        follow_redirects=False,
    )
    assert ok2.status_code == 302


def test_login_handles_missing_or_unparenthesized_user_agent(client):
    resp = client.post(
        "/login",
        data={"roll_no": "TI01", "password": "pass123"},
        headers={"User-Agent": "CustomMobileClient/1.0"},
        follow_redirects=False,
    )
    assert resp.status_code == 302


def test_protected_routes_require_authentication(client):
    for path in (
        "/admin_options",
        "/teacher_dashboard",
        "/studentcnt",
        "/analytics",
        "/attendance_summary_by_student",
        "/prompt",
        "/reset",
        "/reset_password",
        "/qr_scanner",
    ):
        resp = client.get(path, follow_redirects=False)
        assert resp.status_code == 302

    for api_path in ("/profile", "/admin_profile", "/generate_qr_code"):
        resp = client.get(api_path)
        assert resp.status_code == 401


def test_authenticated_teacher_password_reset(app, admin_client):
    resp = admin_client.post(
        "/reset_password",
        data={"new_password": "NewStrongPass9", "confirm_password": "NewStrongPass9"},
        follow_redirects=False,
    )
    assert resp.status_code == 302
    assert "/admin_login" in resp.headers["Location"]

    fresh = app.test_client()
    old_login = fresh.post(
        "/admin_login",
        data={"username": "Nikhil", "password": "NikhilIT"},
    )
    assert b"Invalid username or password" in old_login.data

    new_login = fresh.post(
        "/admin_login",
        data={"username": "Nikhil", "password": "NewStrongPass9"},
        follow_redirects=False,
    )
    assert new_login.status_code == 302
    assert "/admin_options" in new_login.headers["Location"]
