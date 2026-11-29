"""Tests for AI SQL assistant read-only safeguards and endpoint behavior."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from itats.services import ai_service


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT COUNT(*) FROM students",
        "```sql\nSELECT roll_no, name FROM students WHERE department = 'IT';\n```",
        "WITH cte AS (SELECT id FROM lecture_sessions) SELECT COUNT(*) FROM cte",
    ],
)
def test_validate_readonly_sql_allows_safe_selects(sql):
    cleaned = ai_service.validate_readonly_sql(sql)
    assert cleaned.upper().startswith(("SELECT ", "WITH "))


@pytest.mark.parametrize(
    "sql",
    [
        "DROP TABLE students",
        "DELETE FROM students",
        "UPDATE teachers SET password_hash = 'x'",
        "INSERT INTO departments VALUES ('X', 'Y')",
        "PRAGMA table_info(teachers)",
        "SELECT 1; DROP TABLE students",
        "SELECT password_hash FROM teachers",
        "SELECT token_hash FROM qr_tokens",
        "SELECT * FROM students -- bypass",
    ],
)
def test_validate_readonly_sql_blocks_unsafe_queries(sql):
    with pytest.raises(ai_service.UnsafeSQLError):
        ai_service.validate_readonly_sql(sql)


def test_prompt_unconfigured_api_key_graceful_fallback(admin_client):
    resp = admin_client.post("/prompt", data={"textInput": "How many students?"})
    assert resp.status_code == 200
    assert b"GEMINI_API_KEY" in resp.data


def test_prompt_executes_readonly_sql_with_mocked_genai(app, db_path, monkeypatch):
    app.config["GEMINI_API_KEY"] = "fake-key-for-test"

    class FakeModels:
        def __init__(self):
            self.calls = 0

        def generate_content(self, *, model, contents):
            self.calls += 1
            if self.calls == 1:
                return SimpleNamespace(text="SELECT COUNT(*) FROM students WHERE department = 'IT'")
            assert "3" in contents
            return SimpleNamespace(text="There are 3 students in the IT department.")

    class FakeClient:
        def __init__(self, api_key):
            self.models = FakeModels()

    monkeypatch.setattr(ai_service.genai, "Client", FakeClient)

    client = app.test_client()
    client.post("/admin_login", data={"username": "Nikhil", "password": "NikhilIT"})
    resp = client.post("/prompt", data={"textInput": "How many IT students are registered?"})
    assert resp.status_code == 200
    assert b"There are 3 students in the IT department." in resp.data
