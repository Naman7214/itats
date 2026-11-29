"""Teacher dashboard, attendance summaries, and analytics routes."""

from __future__ import annotations

from flask import Flask, jsonify, render_template, request, session

from itats.db import get_db
from itats.services import attendance_service
from itats.utils.constants import LECTURE_TIME_SLOTS, get_subjects_by_year
from itats.utils.decorators import admin_required


def register_routes(app: Flask) -> None:
    """Register teacher attendance management and reporting routes."""

    @app.route("/teacher_dashboard", methods=["GET", "POST"])
    @admin_required
    def teacher_dashboard():
        department = session.get("admin_dept")
        common_ctx = {
            "department": department,
            "subjects_by_year": get_subjects_by_year(department),
            "lecture_time_slots": LECTURE_TIME_SLOTS,
        }
        if request.method == "POST":
            records = attendance_service.get_teacher_records(
                get_db(),
                department=department,
                year=request.form.get("year", ""),
                subject_code=request.form.get("subject_name", ""),
                lecture_date=request.form.get("date", ""),
                time_slot=request.form.get("time_slot", ""),
            )
            return render_template(
                "teacher_dashboard.html",
                records=records,
                no_records_found=not records,
                selected={
                    "year": request.form.get("year", "SE"),
                    "subject_name": request.form.get("subject_name", ""),
                    "time_slot": request.form.get("time_slot", ""),
                    "date": request.form.get("date", ""),
                },
                **common_ctx,
            )

        return render_template("teacher_dashboard.html", selected={}, **common_ctx)

    @app.route("/update_attendance", methods=["POST"])
    @admin_required
    def update_attendance():
        data = request.get_json(silent=True) or {}
        result = attendance_service.mark_attendance_manual(
            get_db(),
            department=session.get("admin_dept"),
            roll_no=data.get("rollno"),
            subject_code=data.get("subject"),
            lecture_date=data.get("date"),
            time_slot=data.get("time"),
            teacher_id=int(session["teacher_id"]),
        )
        status = 400 if "error" in result else 200
        return jsonify(result), status

    @app.route("/studentcnt")
    @admin_required
    def studentcnt():
        return render_template("studentcnt.html")

    @app.route("/attendance_summary", methods=["POST"])
    @admin_required
    def attendance_summary():
        summary = attendance_service.get_daily_summary(
            get_db(),
            department=session.get("admin_dept"),
            year=request.form.get("year"),
            lecture_date=request.form.get("date"),
        )
        return jsonify(summary)

    @app.route("/analytics", methods=["GET", "POST"])
    @admin_required
    def analytics():
        department = session.get("admin_dept")
        plot_html = ""
        error_message = ""

        if request.method == "POST":
            plot_html, error_message = attendance_service.generate_weekly_analytics_html(
                get_db(),
                department=department,
                week_start_date=request.form.get("week_start"),
            )

        return render_template(
            "analytics.html",
            plot_html=plot_html,
            error_message=error_message,
            department=department,
        )

    @app.route("/attendance_summary_by_student", methods=["GET", "POST"])
    @admin_required
    def attendance_summary_by_student():
        if request.method == "POST":
            summary, total_lectures, error_message = (
                attendance_service.get_student_summary_by_range(
                    get_db(),
                    department=session.get("admin_dept"),
                    year=request.form.get("year"),
                    start_date=request.form.get("start_date"),
                    end_date=request.form.get("end_date"),
                )
            )
            if error_message:
                return render_template("attendance.html", error_message=error_message), 404
            return render_template(
                "attendance_summary.html",
                attendance_summary=summary,
                total_lectures=total_lectures,
            )

        return render_template("attendance.html")
