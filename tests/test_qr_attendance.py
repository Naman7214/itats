"""QR lecture session creation, rotation, scan marking, and dashboard toggle tests."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from itats.db import open_connection


def test_create_be_it_lecture_session_and_prevent_duplicates(admin_client):
    # Previously crashed due to `,,` SQL syntax error in legacy app.py
    resp = admin_client.post(
        "/input",
        data={
            "year": "BE",
            "subject_name": "DS",
            "time_slot": "09:00 - 10:00",
            "date": "2026-11-30",
            "instructor_info": "NSD",
        },
    )
    assert resp.status_code == 200
    assert b"QR Attendance System" in resp.data

    # Duplicate session must be rejected
    dup = admin_client.post(
        "/input",
        data={
            "year": "BE",
            "subject_name": "DS",
            "time_slot": "09:00 - 10:00",
            "date": "2026-11-30",
            "instructor_info": "NSD",
        },
        follow_redirects=False,
    )
    assert dup.status_code == 302
    assert "already+exist" in dup.headers["Location"]


def test_elective_filtering_and_qr_scan_flow(app, admin_client, student_client):
    # Create IT TE CC elective lecture (TI01 has CC, TI02 has CS)
    create_resp = admin_client.post(
        "/input",
        data={
            "year": "TE",
            "subject_name": "CC",
            "time_slot": "09:00 - 10:00",
            "date": "2026-11-30",
            "instructor_info": "NSD",
        },
    )
    assert create_resp.status_code == 200

    # Rotate QR token and fetch PNG image
    rotate_resp = admin_client.get("/generate_qr_code")
    assert rotate_resp.status_code == 200
    img_resp = admin_client.get("/qr_image")
    assert img_resp.status_code == 200
    assert img_resp.mimetype == "image/png"
    assert img_resp.data.startswith(b"\x89PNG")

    with admin_client.session_transaction() as sess:
        qr_payload = sess["active_qr_payload"]
        assert "qr_image" not in sess  # PNG is never bloated into session cookie

    # Enrolled student (TI01) scans valid QR payload
    scan_ok = student_client.post("/process_qr_code", json={"qr_code": qr_payload})
    assert scan_ok.status_code == 200
    assert scan_ok.get_json()["message"] == "QR code processed successfully"

    # Tampered QR payload is rejected
    scan_bad = student_client.post("/process_qr_code", json={"qr_code": qr_payload + "tamper"})
    assert "error" in scan_bad.get_json()

    # Non-enrolled student (TI02, enrolled in CS not CC) cannot mark attendance for CC
    ti02_client = app.test_client()
    ti02_client.post(
        "/login",
        data={"roll_no": "TI02", "password": "pass123"},
        headers={"User-Agent": "Mozilla/5.0 (Linux; Android 13; Galaxy)"},
    )
    scan_unauth = ti02_client.post("/process_qr_code", json={"qr_code": qr_payload})
    assert "error" in scan_unauth.get_json()

    # Teacher dashboard shows ONLY TI01 (not TI02), marked present
    dash = admin_client.post(
        "/teacher_dashboard",
        data={
            "year": "TE",
            "subject_name": "CC",
            "time_slot": "09:00 - 10:00",
            "date": "2026-11-30",
        },
    )
    assert dash.status_code == 200
    assert b"TI01" in dash.data
    assert b"TI02" not in dash.data


def test_expired_qr_token_is_rejected_and_teacher_can_mark_manual(
    app, db_path, admin_client, student_client
):
    admin_client.post(
        "/input",
        data={
            "year": "TE",
            "subject_name": "DSBDA",
            "time_slot": "10:00 - 11:00",
            "date": "2026-11-30",
            "instructor_info": "NSD",
        },
    )
    with admin_client.session_transaction() as sess:
        qr_payload = sess["active_qr_payload"]

    # Force token expiration in DB
    past = (datetime.now(UTC) - timedelta(minutes=5)).isoformat()
    conn = open_connection(db_path)
    try:
        conn.execute("UPDATE qr_tokens SET expires_at = ?", (past,))
        conn.commit()
    finally:
        conn.close()

    expired = student_client.post("/process_qr_code", json={"qr_code": qr_payload})
    assert "error" in expired.get_json()

    # Teacher manually toggles TI01 from absent to present
    toggle = admin_client.post(
        "/update_attendance",
        json={
            "rollno": "TI01",
            "subject": "DSBDA",
            "date": "2026-11-30",
            "time": "10:00 - 11:00",
        },
    )
    assert toggle.status_code == 200
    assert toggle.get_json()["message"] == "Attendance updated successfully to present"
