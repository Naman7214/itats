# ITATS — QR-Based Attendance System (v2 Modernized Backend)

A modular, security-hardened Flask backend for the ITATS QR attendance system, refactored from the original single-file prototype while keeping all existing Jinja2 templates compatible.

## Key Improvements in `v2/modern-backend`

- **Modular architecture**: App factory (`itats/__init__.py`), layered config (`itats/config.py`), route modules (`itats/routes/`), business services (`itats/services/`), repositories (`itats/repositories/`), and Flask CLI commands (`itats/cli.py`).
- **Normalized SQLite schema** (`schema.sql` / `itats/db/schema.sql`):
  - Consolidated 3 department attendance tables (`IT_attendance`, `AInDS_attendance`, `Elec_attendance`) into `lecture_sessions` + `attendance_records` with foreign keys and unique constraints.
  - Consolidated 8 `*_TT` timetable tables into `timetables`.
  - Replaced `Admins` and `QR_key` with `teachers` and `qr_tokens`.
  - Cleared all student PII, attendance logs, and legacy QR keys from `students.db` while migrating timetables and salted teacher password hashes.
- **Security & correctness fixes**:
  - Salted password hashing (`werkzeug.security`) for all teacher and student accounts; removed hardcoded `SECRET_KEY` and `GOOGLE_API_KEY` from source.
  - Auth guards (`@admin_required`, `@student_required`) on all protected routes (`/prompt`, `/reset_password`, `/generate_qr_code`, `/qr_image`, `/studentcnt`, `/profile`, `/admin_profile`, etc.).
  - Signed, short-lived, revocable QR tokens (`itsdangerous` + SHA-256 `qr_tokens` with TTL) instead of plain guessable 6-digit keys or base64 PNG images stored in browser cookies.
  - Fixed SQL syntax bug on BE IT lecture creation, single-transaction batch attendance initialization, and multi-lecture-per-day counting in student attendance summaries.
  - Migrated `/prompt` AI assistant to the modern `google-genai` SDK with strict read-only SQL validation and SQLite URI `?mode=ro` execution.
  - Properly registered `close_db` with `app.teardown_appcontext` to eliminate SQLite connection leaks.

## Setup

```zsh
uv venv --python 3.11 .venv
source .venv/bin/activate
uv pip install -e ".[dev]"
cp .env.example .env
```

Set `GEMINI_API_KEY` and `SECRET_KEY` in `.env` as needed.

## Running the App

```zsh
source .venv/bin/activate
python app.py
```

The server starts at `http://127.0.0.1:5000`.

## Useful CLI Commands

```zsh
flask --app app init-db --seed       # Initialize normalized schema and seed timetables/subjects
flask --app app create-student       # Interactively create a student with hashed password
flask --app app create-teacher       # Interactively create a teacher/admin account
flask --app app clear-device TI01    # Clear a student's bound device identifier
flask --app app clear-students       # Wipe student and attendance records
```

## Testing & Linting

```zsh
.venv/bin/pytest
.venv/bin/ruff check itats scripts tests app.py
```
