"""Student and teacher/admin authentication, profile, and password routes."""

from __future__ import annotations

from flask import (
    Flask,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from itats.db import get_db
from itats.services import auth_service
from itats.utils.constants import DEPARTMENTS, YEARS, get_electives_catalog
from itats.utils.decorators import admin_required, student_required


def register_routes(app: Flask) -> None:
    """Register student and admin auth routes."""

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            result = auth_service.authenticate_student(
                get_db(),
                roll_no=request.form.get("roll_no", ""),
                password=request.form.get("password", ""),
                user_agent=request.headers.get("User-Agent"),
                enforce_device_binding=current_app.config["ENFORCE_DEVICE_BINDING"],
                legacy_opera_check=current_app.config["LEGACY_OPERA_CHECK"],
            )
            if not result.ok or result.user is None:
                return render_template("login.html", error=result.error)

            session.permanent = True
            session["student_id"] = result.user["id"]
            session["roll_no"] = result.user["roll_no"]
            session["name"] = result.user["name"]
            session["department"] = result.user["department"]
            session["year"] = result.user["year"]
            session["device_name"] = result.device_name
            session["user_ip"] = request.remote_addr
            return redirect(url_for("qr_scanner"))

        return render_template("login.html")

    @app.route("/register", methods=["GET", "POST"])
    def register():
        context = {
            "departments": DEPARTMENTS,
            "years": YEARS,
            "electives_catalog": get_electives_catalog(),
        }
        if request.method == "POST":
            result = auth_service.register_student(
                get_db(),
                roll_no=request.form.get("roll_no", ""),
                name=request.form.get("name", ""),
                password=request.form.get("password", ""),
                confirm_password=request.form.get("confirm_password", ""),
                department=request.form.get("department"),
                year=request.form.get("year"),
                electives=request.form.getlist("electives"),
            )
            if not result.ok:
                flash(result.error or "Registration failed", "error")
                return render_template("register.html", error=result.error, **context), 400
            flash("Registration successful! Please log in.", "success")
            return redirect(url_for("login"))

        return render_template("register.html", **context)

    @app.route("/profile")
    @student_required
    def profile():
        return jsonify(
            {
                "username": session.get("name"),
                "roll_no": session.get("roll_no"),
                "user_ip": session.get("user_ip"),
                "device_name": session.get("device_name"),
            }
        )

    @app.route("/logout")
    def logout():
        session.clear()
        return jsonify({"message": "Logged out successfully"})

    @app.route("/admin_login", methods=["GET", "POST"])
    def admin_login():
        if request.method == "POST":
            result = auth_service.authenticate_teacher(
                get_db(),
                username=request.form.get("username", ""),
                password=request.form.get("password", ""),
            )
            if not result.ok or result.user is None:
                return render_template("admin_login.html", error=result.error)

            session.permanent = True
            session["admin_username"] = result.user["username"]
            session["admin_dept"] = result.user["department"]
            session["admin_class"] = result.user["class_name"]
            session["teacher_id"] = result.user["id"]
            session["teacher_code"] = result.user["teacher_code"]
            session["is_super_admin"] = bool(result.user["is_super_admin"])
            return redirect(url_for("admin_options"))

        return render_template("admin_login.html")

    @app.route("/admin_options")
    @admin_required
    def admin_options():
        return render_template("admin_options.html", name=session.get("admin_username"))

    @app.route("/admin_profile")
    @admin_required
    def admin_profile():
        return jsonify(
            {
                "admin_username": session.get("admin_username"),
                "admin_dept": session.get("admin_dept"),
                "admin_class": session.get("admin_class"),
            }
        )

    @app.route("/reset", methods=["GET", "POST"])
    @admin_required
    def reset():
        return render_template("reset.html")

    @app.route("/reset_password", methods=["GET", "POST"])
    @admin_required
    def reset_password():
        if request.method == "POST":
            ok, message = auth_service.reset_teacher_password(
                get_db(),
                teacher_id=int(session["teacher_id"]),
                new_password=request.form.get("new_password", ""),
                confirm_password=request.form.get("confirm_password", ""),
            )
            if not ok:
                flash(message, "error")
                return redirect(url_for("reset"))

            session.clear()
            flash(message, "success")
            return redirect(url_for("admin_login"))

        return redirect(url_for("reset"))

    @app.route("/admin_logout")
    def admin_logout():
        session.clear()
        if request.accept_mimetypes.best == "application/json":
            return jsonify({"message": "Admin logged out successfully"})
        return redirect(url_for("admin_login"))
