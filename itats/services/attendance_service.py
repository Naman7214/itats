"""Attendance dashboard queries, manual overrides, summaries, and analytics."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from typing import Any

import plotly.graph_objs as go
from plotly.subplots import make_subplots

from itats.repositories import attendance_repo, student_repo
from itats.utils.constants import DEPARTMENTS, YEARS

_DAYS_OF_WEEK = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)


def get_teacher_records(
    conn: sqlite3.Connection,
    *,
    department: str | None,
    year: str,
    subject_code: str,
    lecture_date: str,
    time_slot: str,
) -> list[dict[str, Any]]:
    """Fetch lecture attendance records for the teacher dashboard."""
    if department not in DEPARTMENTS:
        return []
    return attendance_repo.get_records_for_dashboard(
        conn,
        department=department,
        year=year,
        subject_code=subject_code,
        lecture_date=lecture_date,
        time_slot=time_slot,
    )


def mark_attendance_manual(
    conn: sqlite3.Connection,
    *,
    department: str | None,
    roll_no: str | None,
    subject_code: str | None,
    lecture_date: str | None,
    time_slot: str | None,
    teacher_id: int,
) -> dict[str, str]:
    """Allow an authenticated teacher to mark an absent student present."""
    if department not in DEPARTMENTS:
        return {"error": "Department is not assigned to this account"}
    if not (roll_no and subject_code and lecture_date and time_slot):
        return {"error": "Missing required fields"}

    scanned_at = datetime.now().strftime("%I:%M:%S %p")
    status = attendance_repo.mark_present_by_teacher(
        conn,
        department=department,
        roll_no=roll_no.strip().upper(),
        subject_code=subject_code.strip(),
        lecture_date=lecture_date.strip(),
        time_slot=time_slot.strip(),
        teacher_id=teacher_id,
        scanned_at=scanned_at,
    )
    if status == "updated":
        return {"message": "Attendance updated successfully to present"}
    return {"message": "Attendance is already marked as present or record not found"}


def get_daily_summary(
    conn: sqlite3.Connection,
    *,
    department: str | None,
    year: str | None,
    lecture_date: str | None,
) -> dict[str, dict[str, dict[str, int]]]:
    """Return nested {subject: {time_slot: {present_count, absent_count}}} mapping."""
    if department not in DEPARTMENTS or year not in YEARS or not lecture_date:
        return {}

    rows = attendance_repo.get_daily_subject_summary(
        conn,
        department=department,
        year=year,
        lecture_date=lecture_date.strip(),
    )
    summary: dict[str, dict[str, dict[str, int]]] = {}
    for row in rows:
        subject = row["subject_code"]
        slot = row["time_slot"]
        summary.setdefault(subject, {})[slot] = {
            "present_count": int(row["present_count"]),
            "absent_count": int(row["absent_count"]),
        }
    return summary


def get_student_summary_by_range(
    conn: sqlite3.Connection,
    *,
    department: str | None,
    year: str | None,
    start_date: str | None,
    end_date: str | None,
) -> tuple[dict[str, dict[str, int]], dict[str, int], str | None]:
    """Build per-student attendance counts across subjects for a date range."""
    if department not in DEPARTMENTS:
        return {}, {}, "Department is not assigned to this account."
    if not (year in YEARS and start_date and end_date):
        return {}, {}, "Missing or invalid required fields."

    roll_nos = student_repo.list_roll_nos_by_dept_year(conn, department, year)
    if not roll_nos:
        return {}, {}, "No students found for the selected department and year."

    total_lectures, attended_rows = attendance_repo.get_student_summary_range(
        conn,
        department=department,
        year=year,
        start_date=start_date.strip(),
        end_date=end_date.strip(),
    )
    if not total_lectures:
        return {}, {}, "No lecture data found for the selected date range."

    attendance_summary: dict[str, dict[str, int]] = {
        roll_no: dict.fromkeys(total_lectures, 0) for roll_no in roll_nos
    }
    for row in attended_rows:
        roll_no = row["roll_no"]
        subject = row["subject_code"]
        if roll_no in attendance_summary and subject in total_lectures:
            attendance_summary[roll_no][subject] = int(row["lectures_attended"])

    return attendance_summary, total_lectures, None


def generate_weekly_analytics_html(
    conn: sqlite3.Connection,
    *,
    department: str | None,
    week_start_date: str | None,
) -> tuple[str, str]:
    """Generate a Plotly HTML bar chart of daily attendance percentage for a week.

    Returns (plot_html, error_message).
    """
    if department not in DEPARTMENTS:
        return "", "No academic department is assigned to this account."
    if not week_start_date:
        return "", "Please select a start date."

    try:
        week_start = datetime.strptime(week_start_date.strip(), "%Y-%m-%d")
    except ValueError:
        return "", "Invalid date format. Please use YYYY-MM-DD."

    week_end = week_start + timedelta(days=6)
    rows = attendance_repo.get_weekly_attendance_by_date(
        conn,
        department=department,
        start_date=week_start.strftime("%Y-%m-%d"),
        end_date=week_end.strftime("%Y-%m-%d"),
    )
    if not rows:
        return "", "No attendance data available for the selected week."

    day_totals: dict[str, dict[str, int]] = {
        day: {"total": 0, "present": 0} for day in _DAYS_OF_WEEK
    }
    for row in rows:
        day_name = datetime.strptime(row["lecture_date"], "%Y-%m-%d").strftime("%A")
        day_totals[day_name]["total"] += int(row["total_count"])
        day_totals[day_name]["present"] += int(row["present_count"])

    percentages = {
        day: (counts["present"] / counts["total"] * 100.0) if counts["total"] > 0 else 0.0
        for day, counts in day_totals.items()
    }

    fig = make_subplots(
        rows=1,
        cols=1,
        subplot_titles=[
            f"Attendance Percentage by Day of the Week (Week of {week_start_date})"
        ],
    )
    fig.add_trace(
        go.Bar(
            x=list(percentages.keys()),
            y=list(percentages.values()),
            name="Attendance Percentage",
        )
    )
    fig.update_yaxes(range=[0, 100], title_text="Percentage")
    return fig.to_html(full_html=False), ""
