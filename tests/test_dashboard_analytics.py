"""Summary reports and Plotly analytics tests."""

from __future__ import annotations


def test_daily_and_multi_slot_student_summary(app, admin_client, student_client):
    # Create two DSBDA lectures on the same day in different time slots
    for slot in ("09:00 - 10:00", "10:00 - 11:00"):
        resp = admin_client.post(
            "/input",
            data={
                "year": "TE",
                "subject_name": "DSBDA",
                "time_slot": slot,
                "date": "2026-11-30",
                "instructor_info": "NSD",
            },
        )
        assert resp.status_code == 200

    with admin_client.session_transaction() as sess:
        second_qr = sess["active_qr_payload"]

    # TI01 scans only the second lecture (1 out of 2)
    scan = student_client.post("/process_qr_code", json={"qr_code": second_qr})
    assert scan.get_json()["message"] == "QR code processed successfully"

    daily = admin_client.post(
        "/attendance_summary",
        data={"date": "2026-11-30", "year": "TE"},
    )
    assert daily.status_code == 200
    data = daily.get_json()
    assert data["DSBDA"]["09:00 - 10:00"] == {"present_count": 0, "absent_count": 2}
    assert data["DSBDA"]["10:00 - 11:00"] == {"present_count": 1, "absent_count": 1}

    # Verify student summary counts 2 lectures (not 1 via COUNT(DISTINCT date))
    range_resp = admin_client.post(
        "/attendance_summary_by_student",
        data={"year": "TE", "start_date": "2026-11-29", "end_date": "2026-12-01"},
    )
    assert range_resp.status_code == 200
    assert b"DSBDA (2)" in range_resp.data


def test_analytics_renders_chart_and_handles_super_admin(app, admin_client):
    admin_client.post(
        "/input",
        data={
            "year": "TE",
            "subject_name": "WAD",
            "time_slot": "02:00 - 03:00",
            "date": "2026-11-30",
            "instructor_info": "BPV",
        },
    )
    chart = admin_client.post("/analytics", data={"week_start": "2026-11-30"})
    assert chart.status_code == 200
    assert b"plotly" in chart.data.lower()

    # Super admin with NULL department gets a graceful message instead of ValueError
    super_client = app.test_client()
    super_client.post("/admin_login", data={"username": "super", "password": "super@123"})
    super_chart = super_client.post("/analytics", data={"week_start": "2026-11-30"})
    assert super_chart.status_code == 200
    assert b"No academic department is assigned" in super_chart.data
