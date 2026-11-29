# ITATS — QR-Based Attendance System (v2 Modernized App)

A modular, security-hardened Flask application for the ITATS QR attendance system, upgraded across both backend and frontend (`v2/modern-ui` branched from `v2/modern-backend`).

## Key Improvements

### Backend & Database (`v2/modern-backend`)
- **Modular architecture**: App factory (`itats/__init__.py`), layered config (`itats/config.py`), route modules (`itats/routes/`), business services (`itats/services/`), repositories (`itats/repositories/`), and Flask CLI commands (`itats/cli.py`).
- **Normalized SQLite schema** (`schema.sql` / `itats/db/schema.sql`):
  - Consolidated `IT_attendance`, `AInDS_attendance`, and `Elec_attendance` into `lecture_sessions` + `attendance_records` with foreign keys and unique constraints.
  - Consolidated 8 `*_TT` timetable tables into `timetables`.
  - Replaced `Admins` and `QR_key` with `teachers` and `qr_tokens`.
  - Cleared all student PII, attendance logs, and legacy QR keys from `students.db` while migrating timetables and salted teacher password hashes.
- **Security & correctness fixes**:
  - Salted password hashing (`werkzeug.security`) for all teacher and student accounts; removed hardcoded `SECRET_KEY` and `GOOGLE_API_KEY` from source.
  - Auth guards (`@admin_required`, `@student_required`) on all protected routes.
  - Signed, short-lived, revocable QR tokens (`itsdangerous` + SHA-256 `qr_tokens` with TTL) instead of guessable 6-digit keys or session-stored base64 PNG images.
  - Fixed BE IT SQL syntax crash, single-transaction batch attendance initialization, and multi-lecture-per-day counting in student summaries.
  - Migrated `/prompt` AI assistant to `google-genai` with strict read-only SQL validation and SQLite URI `?mode=ro` execution.

### Modernized UI & Deduplication (`v2/modern-ui`)
- **Shared layout & design system**: `templates/base.html`, `templates/partials/admin_nav.html`, `static/css/app.css`, and `static/js/app.js`.
- **Unified timetable**: Replaced 11 duplicated/orphaned `*_tt.html` templates and dead `admin_dashboard.html` (~5,500 lines) with a single data-driven `templates/timetable.html`.
- **Canonical subject/slot injection**: Eliminated duplicated JS subject arrays in `input.html` and `teacher_dashboard.html` by serving `subjects_by_year` and `lecture_time_slots` directly from `itats/utils/constants.py`.
- **Upgraded views**: Responsive portal cards, department/year/elective-aware student registration, live roster search & CSV export, attendance % badges, and chat-style AI query UI.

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
