"""Integration tests for unified templates, shared assets, and registration electives."""

from __future__ import annotations


def test_register_with_explicit_department_year_and_electives(app, client, admin_client):
    reg = client.post(
        "/register",
        data={
            "roll_no": "TI88",
            "name": "Elective Student",
            "department": "IT",
            "year": "TE",
            "electives": ["CC"],
            "password": "secret88",
            "confirm_password": "secret88",
        },
        follow_redirects=False,
    )
    assert reg.status_code == 302

    # Create a CC lecture; TI88 must be enrolled in the roster automatically
    admin_client.post(
        "/input",
        data={
            "year": "TE",
            "subject_name": "CC",
            "time_slot": "09:00 - 10:00",
            "date": "2026-12-01",
            "instructor_info": "JRC",
        },
    )
    dash = admin_client.post(
        "/teacher_dashboard",
        data={
            "year": "TE",
            "subject_name": "CC",
            "time_slot": "09:00 - 10:00",
            "date": "2026-12-01",
        },
    )
    assert dash.status_code == 200
    assert b"TI88" in dash.data
    assert b"ELECTIVE STUDENT" in dash.data


def test_unified_timetable_renders_breaks_and_extended_slots(admin_client):
    it_se = admin_client.get("/it_se_tt")
    assert it_se.status_code == 200
    assert b"Long Break" in it_se.data
    assert b"12:15 - 01:00" in it_se.data
    assert b"handleLectureClick" in it_se.data

    it_te = admin_client.get("/it_te_tt")
    assert it_te.status_code == 200
    assert b"04:00 - 05:00" in it_te.data
    assert b"Elective 2" in it_te.data


def test_shared_assets_and_modern_views_render(client, admin_client):
    for path in ("/", "/login", "/register", "/admin_login", "/developers"):
        resp = client.get(path)
        assert resp.status_code == 200
        assert b"/static/css/app.css" in resp.data
        assert b"/static/js/app.js" in resp.data

    for path in (
        "/admin_options",
        "/input",
        "/teacher_dashboard",
        "/studentcnt",
        "/analytics",
        "/attendance_summary_by_student",
        "/prompt",
        "/reset",
    ):
        resp = admin_client.get(path)
        assert resp.status_code == 200
        assert b"/static/css/app.css" in resp.data
        assert b"openAdminProfileModal" in resp.data
