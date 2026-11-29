-- Normalized ITATS SQLite Schema (canonical schema source: itats/db/schema.sql)

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS departments (
    code TEXT PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    department TEXT NOT NULL REFERENCES departments(code) ON DELETE CASCADE,
    year TEXT NOT NULL CHECK (year IN ('SE', 'TE', 'BE')),
    code TEXT NOT NULL,
    is_elective INTEGER NOT NULL DEFAULT 0 CHECK (is_elective IN (0, 1)),
    UNIQUE (department, year, code)
);

CREATE TABLE IF NOT EXISTS teachers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    teacher_code INTEGER UNIQUE,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    department TEXT REFERENCES departments(code) ON DELETE SET NULL,
    acronym TEXT,
    class_name TEXT,
    division TEXT,
    is_super_admin INTEGER NOT NULL DEFAULT 0 CHECK (is_super_admin IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    roll_no TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    department TEXT NOT NULL REFERENCES departments(code) ON DELETE RESTRICT,
    year TEXT NOT NULL CHECK (year IN ('SE', 'TE', 'BE')),
    device_name TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS student_electives (
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    subject_id INTEGER NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    PRIMARY KEY (student_id, subject_id)
);

CREATE TABLE IF NOT EXISTS timetables (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    department TEXT NOT NULL REFERENCES departments(code) ON DELETE CASCADE,
    year TEXT NOT NULL CHECK (year IN ('SE', 'TE', 'BE')),
    day TEXT NOT NULL CHECK (day IN ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday')),
    time_slot TEXT NOT NULL,
    subject TEXT,
    instructor TEXT,
    room TEXT,
    UNIQUE (department, year, day, time_slot)
);

CREATE TABLE IF NOT EXISTS lecture_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    department TEXT NOT NULL REFERENCES departments(code) ON DELETE RESTRICT,
    year TEXT NOT NULL CHECK (year IN ('SE', 'TE', 'BE')),
    subject_code TEXT NOT NULL,
    lecture_date TEXT NOT NULL,
    time_slot TEXT NOT NULL,
    teacher_id INTEGER NOT NULL REFERENCES teachers(id) ON DELETE RESTRICT,
    is_assigned_teacher INTEGER NOT NULL DEFAULT 0 CHECK (is_assigned_teacher IN (0, 1)),
    qr_generated_at TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (department, year, subject_code, lecture_date, time_slot)
);

CREATE TABLE IF NOT EXISTS attendance_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL REFERENCES lecture_sessions(id) ON DELETE CASCADE,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    present INTEGER NOT NULL DEFAULT 0 CHECK (present IN (0, 1)),
    scanned_at TEXT,
    marked_by_teacher_id INTEGER REFERENCES teachers(id) ON DELETE SET NULL,
    UNIQUE (session_id, student_id)
);

CREATE TABLE IF NOT EXISTS qr_tokens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL REFERENCES lecture_sessions(id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    expires_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_students_dept_year ON students(department, year);
CREATE INDEX IF NOT EXISTS idx_timetables_dept_year ON timetables(department, year, day, time_slot);
CREATE INDEX IF NOT EXISTS idx_sessions_lookup ON lecture_sessions(department, year, lecture_date, subject_code, time_slot);
CREATE INDEX IF NOT EXISTS idx_attendance_session ON attendance_records(session_id, present);
CREATE INDEX IF NOT EXISTS idx_attendance_student ON attendance_records(student_id);
CREATE INDEX IF NOT EXISTS idx_qr_tokens_session ON qr_tokens(session_id, expires_at);
