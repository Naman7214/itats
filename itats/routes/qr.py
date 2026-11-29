"""QR generation, display, and student scan routes."""

from __future__ import annotations

import io

from flask import (
    Flask,
    current_app,
    flash,
    jsonify,
    make_response,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)

from itats.db import get_db
from itats.services import qr_service
from itats.utils.constants import LECTURE_TIME_SLOTS, get_subjects_by_year
from itats.utils.decorators import admin_required, student_required


def register_routes(app: Flask) -> None:
    """Register QR lecture session and scanner routes."""

    @app.route("/input", methods=["GET", "POST"])
    @admin_required
    def input():
        department = session.get("admin_dept")
        subjects_by_year = get_subjects_by_year(department)

        if request.method == "POST":
            year = request.form.get("year", "")
            subject_code = request.form.get("subject_name", "")
            lecture_date = request.form.get("date", "")
            time_slot = request.form.get("time_slot", "")
            result = qr_service.create_lecture_qr(
                get_db(),
                department=department,
                year=year,
                subject_code=subject_code,
                lecture_date=lecture_date,
                time_slot=time_slot,
                teacher_id=int(session["teacher_id"]),
                instructor_acronym=request.form.get("instructor_info"),
                secret_key=current_app.config["SECRET_KEY"],
                ttl_seconds=current_app.config["QR_TOKEN_TTL_SECONDS"],
            )
            if not result.ok:
                error_message = result.error or "QR code generation failed."
                flash(error_message, "error")
                return redirect(url_for("input", error=error_message))

            session["active_lecture_id"] = result.session_id
            session["active_qr_payload"] = result.qr_data
            return render_template(
                "index.html",
                qr_data=result.qr_data,
                qr_image=result.qr_image_base64,
                lecture_meta={
                    "department": department,
                    "year": year,
                    "subject_name": subject_code,
                    "date": lecture_date,
                    "time_slot": time_slot,
                },
            )

        return render_template(
            "input.html",
            department=department or "Unknown",
            subjects_by_year=subjects_by_year,
            lecture_time_slots=LECTURE_TIME_SLOTS,
        )

    @app.route("/generate_qr_code")
    @admin_required
    def generate_qrcode():
        lecture_id = session.get("active_lecture_id")
        if not lecture_id:
            return "No active lecture session", 400

        try:
            payload, _ = qr_service.rotate_qr_token(
                get_db(),
                session_id=int(lecture_id),
                secret_key=current_app.config["SECRET_KEY"],
                ttl_seconds=current_app.config["QR_TOKEN_TTL_SECONDS"],
            )
        except ValueError as exc:
            return str(exc), 404

        session["active_qr_payload"] = payload
        return "QR code generated successfully"

    @app.route("/qr_image")
    @admin_required
    def qr_image():
        payload = session.get("active_qr_payload")
        if not payload:
            return "", 404

        png_bytes = qr_service.render_qr_png_bytes(payload)
        response = make_response(send_file(io.BytesIO(png_bytes), mimetype="image/png"))
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        return response

    @app.route("/qr_scanner")
    @student_required
    def qr_scanner():
        return render_template("qr_scanner.html")

    @app.route("/process_qr_code", methods=["POST"])
    @student_required
    def process_qr_code():
        data = request.get_json(silent=True) or {}
        _, payload = qr_service.process_scanned_qr(
            get_db(),
            qr_payload=data.get("qr_code"),
            student_id=int(session["student_id"]),
            secret_key=current_app.config["SECRET_KEY"],
        )
        return jsonify(payload)
