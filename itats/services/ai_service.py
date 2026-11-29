"""Gemini-powered natural language to read-only SQL assistant."""

from __future__ import annotations

import logging
import re
from pathlib import Path

from google import genai

from itats.db.connection import open_connection

logger = logging.getLogger(__name__)

_FORBIDDEN_SQL_KEYWORDS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|DETACH|"
    r"PRAGMA|VACUUM|REINDEX|LOAD_EXTENSION|GRANT|REVOKE)\b",
    re.IGNORECASE,
)
_FORBIDDEN_SENSITIVE_IDENTIFIERS = re.compile(
    r"\b(password_hash|password|token_hash|qr_tokens|sqlite_master|sqlite_schema)\b",
    re.IGNORECASE,
)
_CODE_FENCE_RE = re.compile(r"^```(?:sql)?\s*|\s*```$", re.IGNORECASE | re.MULTILINE)

SCHEMA_PROMPT = """
You are an assistant for the ITATS college attendance system.
Convert the user's English question into a single SQLite SELECT query, OR if the user is
simply greeting you, reply directly with a friendly greeting.
Never output markdown code fences (```), explanations around SQL, or non-SELECT statements.
If the user asks to modify, insert, update, delete, drop data, or expose passwords/tokens,
respond with exactly: Can't do that!!

Database schema (SQLite):
- departments(code TEXT PRIMARY KEY, name TEXT) -- codes: 'IT', 'AInDS', 'Electrical'
- subjects(id INTEGER, department TEXT, year TEXT, code TEXT, is_elective INTEGER)
  -- year is 'SE', 'TE', or 'BE'
- teachers(id INTEGER, teacher_code INTEGER, username TEXT, department TEXT, acronym TEXT,
  class_name TEXT, division TEXT, is_super_admin INTEGER)
- students(id INTEGER, roll_no TEXT, name TEXT, department TEXT, year TEXT, device_name TEXT)
- student_electives(student_id INTEGER, subject_id INTEGER)
- timetables(id INTEGER, department TEXT, year TEXT, day TEXT, time_slot TEXT, subject TEXT,
  instructor TEXT, room TEXT)
- lecture_sessions(id INTEGER, department TEXT, year TEXT, subject_code TEXT,
  lecture_date TEXT, time_slot TEXT, teacher_id INTEGER, is_assigned_teacher INTEGER,
  qr_generated_at TEXT)
- attendance_records(id INTEGER, session_id INTEGER, student_id INTEGER,
  present INTEGER, scanned_at TEXT, marked_by_teacher_id INTEGER)
  -- present is 1 for present, 0 for absent

Rules:
- Only generate read-only SELECT (or WITH ... SELECT) SQL queries.
- Never select password_hash or token_hash.
- Limit broad row listings with LIMIT 50 when appropriate.
""".strip()

ANSWER_PROMPT = """
You are an assistant summarizing database results for an ITATS faculty member.
Given the user's original question and the query result rows, provide a clear, concise
natural-language answer. Do not mention SQL queries, table names, or internal schemas.
If no matching data was found, state that politely and clearly.
""".strip()


class UnsafeSQLError(ValueError):
    """Raised when an LLM-generated SQL string violates read-only policy."""


def validate_readonly_sql(raw_sql: str) -> str:
    """Validate and normalize an LLM-generated SQL string to strictly read-only SELECT."""
    cleaned = _CODE_FENCE_RE.sub("", raw_sql).strip()
    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].strip()

    if not cleaned:
        raise UnsafeSQLError("Empty SQL query.")
    if ";" in cleaned:
        raise UnsafeSQLError("Multiple SQL statements are not allowed.")
    if "--" in cleaned or "/*" in cleaned:
        raise UnsafeSQLError("SQL comments are not allowed.")

    upper = cleaned.upper()
    if not (upper.startswith("SELECT ") or upper.startswith("WITH ")):
        raise UnsafeSQLError("Only SELECT queries are permitted.")
    if _FORBIDDEN_SQL_KEYWORDS.search(cleaned):
        raise UnsafeSQLError("Mutating or administrative SQL keywords are forbidden.")
    if _FORBIDDEN_SENSITIVE_IDENTIFIERS.search(cleaned):
        raise UnsafeSQLError("Querying sensitive credential or internal tables is forbidden.")

    return cleaned


def _execute_readonly_query(db_path: str | Path, sql: str, max_rows: int = 100) -> list[tuple]:
    conn = open_connection(db_path, readonly=True)
    try:
        cur = conn.execute(sql)
        rows = cur.fetchmany(max_rows)
        cur.close()
        return [tuple(row) for row in rows]
    finally:
        conn.close()


def answer_user_prompt(
    *,
    user_input: str,
    db_path: str | Path,
    api_key: str,
    model_name: str = "gemini-2.5-flash",
) -> str:
    """Convert natural language to read-only SQL, run it safely, and summarize."""
    cleaned_input = user_input.strip()
    if not cleaned_input:
        return "Please enter a question."
    if not api_key:
        return "AI assistant is not configured. Set GEMINI_API_KEY in your .env file."

    client = genai.Client(api_key=api_key)
    try:
        sql_gen = client.models.generate_content(
            model=model_name,
            contents=f"{SCHEMA_PROMPT}\n\nUser question: {cleaned_input}",
        )
        candidate = (sql_gen.text or "").strip()
    except Exception as exc:
        logger.warning("Gemini SQL generation failed: %s", exc)
        return "Unable to reach the AI assistant right now. Please try again later."

    if candidate == "Can't do that!!":
        return candidate

    try:
        safe_sql = validate_readonly_sql(candidate)
    except UnsafeSQLError:
        # Either a plain-text greeting from Gemini or an unsafe query attempt.
        if _FORBIDDEN_SQL_KEYWORDS.search(candidate) or _FORBIDDEN_SENSITIVE_IDENTIFIERS.search(
            candidate
        ):
            return "Can't do that!!"
        return candidate or "I couldn't process that request."

    try:
        rows = _execute_readonly_query(db_path, safe_sql)
    except Exception as exc:
        logger.warning("Read-only SQL execution failed for %r: %s", safe_sql, exc)
        return "I couldn't retrieve data for that question. Try rephrasing it more specifically."

    formatted_rows = ", ".join(" ".join(map(str, row)) for row in rows) if rows else "No records"
    try:
        summary_resp = client.models.generate_content(
            model=model_name,
            contents=(
                f"{ANSWER_PROMPT}\n\n"
                f"User query: {cleaned_input}\n"
                f"Query result: {formatted_rows}"
            ),
        )
        return (summary_resp.text or "").strip() or formatted_rows
    except Exception as exc:
        logger.warning("Gemini summary formatting failed: %s", exc)
        return formatted_rows
