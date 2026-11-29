"""Department and year timetable routes."""

from __future__ import annotations

from flask import Flask, redirect, render_template, session, url_for

from itats.db import get_db
from itats.repositories import timetable_repo
from itats.utils.constants import TIMETABLE_ROUTES
from itats.utils.decorators import admin_required

_DEPT_DEFAULT_ROUTE = {
    "IT": "it_se_tt",
    "Electrical": "elect_se_tt",
    "AInDS": "ainds_se_tt",
}


def register_routes(app: Flask) -> None:
    """Register unified timetable view handlers."""

    def _make_timetable_view(department: str, year: str, template_name: str):
        @admin_required
        def view():
            timetable_data = timetable_repo.get_schedule(get_db(), department, year)
            return render_template(template_name, timetable_data=timetable_data)

        return view

    for path, endpoint, department, year, template_name in TIMETABLE_ROUTES:
        app.add_url_rule(
            path,
            endpoint=endpoint,
            view_func=_make_timetable_view(department, year, template_name),
        )

    @app.route("/Check_route")
    @admin_required
    def Check_route():
        department = session.get("admin_dept")
        target = _DEPT_DEFAULT_ROUTE.get(department, "it_se_tt")
        return redirect(url_for(target))
