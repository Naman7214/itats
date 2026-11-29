"""Public landing and informational routes."""

from __future__ import annotations

from flask import Flask, render_template


def register_routes(app: Flask) -> None:
    """Register public routes."""

    @app.route("/")
    def home() -> str:
        return render_template("home.html")

    @app.route("/developers")
    def developers() -> str:
        return render_template("developers.html")
