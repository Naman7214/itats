"""Modular route registration."""

from __future__ import annotations

from flask import Flask

from . import assistant, auth, dashboard, main, qr, timetable


def register_routes(app: Flask) -> None:
    """Register all route modules on the Flask application."""
    main.register_routes(app)
    auth.register_routes(app)
    timetable.register_routes(app)
    qr.register_routes(app)
    dashboard.register_routes(app)
    assistant.register_routes(app)
