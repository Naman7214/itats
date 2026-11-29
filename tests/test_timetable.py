"""Timetable routes and department routing tests."""

from __future__ import annotations

import pytest


@pytest.mark.parametrize(
    "path",
    [
        "/it_se_tt",
        "/it_te_tt",
        "/it_be_tt",
        "/elect_se_tt",
        "/elect_te_tt",
        "/elect_be_tt",
        "/ainds_se_tt",
        "/ainds_te_tt",
    ],
)
def test_timetable_routes_render_for_admin(admin_client, path):
    resp = admin_client.get(path)
    assert resp.status_code == 200
    assert b"Monday" in resp.data


def test_check_route_redirects_by_teacher_department(app):
    it_client = app.test_client()
    it_client.post("/admin_login", data={"username": "Nikhil", "password": "NikhilIT"})
    assert "/it_se_tt" in it_client.get("/Check_route", follow_redirects=False).headers["Location"]

    el_client = app.test_client()
    el_client.post("/admin_login", data={"username": "Anagha", "password": "AnaghaEL"})
    assert (
        "/elect_se_tt"
        in el_client.get("/Check_route", follow_redirects=False).headers["Location"]
    )
