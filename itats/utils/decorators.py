"""Route authentication decorators."""

from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from typing import Any

from flask import jsonify, redirect, request, session, url_for


def _expects_json() -> bool:
    if request.is_json:
        return True
    json_paths = {
        "/admin_profile",
        "/attendance_summary",
        "/update_attendance",
        "/process_qr_code",
        "/profile",
        "/generate_qr_code",
    }
    return request.path in json_paths


def admin_required(view: Callable[..., Any]) -> Callable[..., Any]:
    """Require an authenticated teacher/admin session."""

    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        if "admin_username" not in session or "teacher_id" not in session:
            if _expects_json():
                return jsonify({"error": "Unauthorized"}), 401
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)

    return wrapped


def student_required(view: Callable[..., Any]) -> Callable[..., Any]:
    """Require an authenticated student session."""

    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        if "roll_no" not in session or "student_id" not in session:
            if _expects_json():
                return jsonify({"error": "Unauthorized"}), 401
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped
