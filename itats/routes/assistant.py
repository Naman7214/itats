"""AI SQL assistant route."""

from __future__ import annotations

from flask import Flask, current_app, render_template, request

from itats.services import ai_service
from itats.utils.decorators import admin_required


def register_routes(app: Flask) -> None:
    """Register the authenticated natural-language query route."""

    @app.route("/prompt", methods=["GET", "POST"])
    @admin_required
    def prompt():
        if request.method == "POST":
            user_input = request.form.get("textInput", "")
            response = ai_service.answer_user_prompt(
                user_input=user_input,
                db_path=current_app.config["DATABASE"],
                api_key=current_app.config["GEMINI_API_KEY"],
                model_name=current_app.config["GEMINI_MODEL"],
            )
            return render_template("prompt.html", user_input=user_input, response=response)

        return render_template("prompt.html", response=None)
