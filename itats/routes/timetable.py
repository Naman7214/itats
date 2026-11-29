"""Unified department and year timetable routes."""

from __future__ import annotations

from flask import Flask, redirect, render_template, session, url_for

from itats.db import get_db
from itats.repositories import timetable_repo
from itats.utils.constants import (
    BREAK_SLOTS,
    DEPARTMENT_NAMES,
    DEPARTMENT_YEARS,
    ELECTIVE_GROUPS,
    TIMETABLE_ROUTES,
    TIMETABLE_URL_PREFIX,
    WEEKDAYS,
    get_clickable_subjects,
    get_timetable_slots,
)
from itats.utils.decorators import admin_required

_DEPT_DEFAULT_ROUTE = {
    "IT": "it_se_tt",
    "Electrical": "elect_se_tt",
    "AInDS": "ainds_se_tt",
}


def register_routes(app: Flask) -> None:
    """Register unified timetable view handlers."""

    def _make_timetable_view(department: str, year: str):
        @admin_required
        def view():
            rows = timetable_repo.get_schedule(get_db(), department, year)
            schedule_grid = {(row["time_slot"], row["day"]): row for row in rows}
            return render_template(
                "timetable.html",
                department=department,
                department_name=DEPARTMENT_NAMES.get(department, department),
                year=year,
                available_years=DEPARTMENT_YEARS[department],
                url_prefix=TIMETABLE_URL_PREFIX[department],
                department_prefixes=TIMETABLE_URL_PREFIX,
                weekdays=WEEKDAYS,
                time_slots=get_timetable_slots(department, year),
                break_slots=BREAK_SLOTS,
                schedule_grid=schedule_grid,
                clickable_subjects=get_clickable_subjects(department, year),
                elective_groups=ELECTIVE_GROUPS,
            )

        return view

    for path, endpoint, department, year, _legacy_tpl in TIMETABLE_ROUTES:
        app.add_url_rule(
            path,
            endpoint=endpoint,
            view_func=_make_timetable_view(department, year),
        )

    @app.route("/Check_route")
    @admin_required
    def Check_route():
        department = session.get("admin_dept")
        target = _DEPT_DEFAULT_ROUTE.get(department, "it_se_tt")
        return redirect(url_for(target))
