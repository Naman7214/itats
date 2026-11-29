"""Domain constants for departments, years, subjects, and timetable routing."""

from __future__ import annotations

from collections import defaultdict

DEPARTMENTS: tuple[str, ...] = ("IT", "AInDS", "Electrical")

DEPARTMENT_NAMES: dict[str, str] = {
    "IT": "Information Technology",
    "AInDS": "Artificial Intelligence & Data Science",
    "Electrical": "Electrical Engineering",
}

YEARS: tuple[str, ...] = ("SE", "TE", "BE")

DEPARTMENT_YEARS: dict[str, tuple[str, ...]] = {
    "IT": ("SE", "TE", "BE"),
    "Electrical": ("SE", "TE", "BE"),
    "AInDS": ("SE", "TE"),
}

TIMETABLE_URL_PREFIX: dict[str, str] = {
    "IT": "it",
    "Electrical": "elect",
    "AInDS": "ainds",
}

WEEKDAYS: tuple[str, ...] = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
)

IT_SE_TIME_SLOTS: tuple[str, ...] = (
    "09:00 - 10:00",
    "10:00 - 11:00",
    "11:00 - 11:15",
    "11:15 - 12:15",
    "12:15 - 01:00",
    "01:00 - 02:00",
    "02:00 - 03:00",
    "03:00 - 04:00",
)

STANDARD_TIME_SLOTS: tuple[str, ...] = (
    "09:00 - 10:00",
    "10:00 - 11:00",
    "11:00 - 11:15",
    "11:15 - 12:15",
    "12:15 - 01:15",
    "01:15 - 02:00",
    "02:00 - 03:00",
    "03:00 - 04:00",
)

EXTENDED_TIME_SLOTS: tuple[str, ...] = (*STANDARD_TIME_SLOTS, "04:00 - 05:00")

LECTURE_TIME_SLOTS: tuple[str, ...] = (
    "09:00 - 10:00",
    "10:00 - 11:00",
    "11:15 - 12:15",
    "12:15 - 01:00",
    "12:15 - 01:15",
    "01:00 - 02:00",
    "02:00 - 03:00",
    "03:00 - 04:00",
    "04:00 - 05:00",
)

BREAK_SLOTS: frozenset[str] = frozenset({"11:00 - 11:15", "12:15 - 01:00", "01:15 - 02:00"})

ELECTIVE_GROUPS: dict[str, dict[str, dict[str, str]]] = {
    "Elective 2": {
        "CC": {"label": "CC — Cloud Computing", "instructor": "JRC"},
        "CS": {"label": "CS — Cybersecurity", "instructor": "SAK"},
    },
    "Elective 5": {
        "NLP": {"label": "NLP — Natural Language Processing"},
        "SC": {"label": "SC — Social Computing"},
    },
    "Elective 6": {
        "BAI": {"label": "BAI — Business Analytics & Intelligence"},
        "BT": {"label": "BT — Blockchain Technology"},
    },
}

# (department, year, code, is_elective)
SUBJECT_CATALOG: tuple[tuple[str, str, str, bool], ...] = (
    # IT
    ("IT", "SE", "DBMS", False),
    ("IT", "SE", "SE", False),
    ("IT", "SE", "EM-3", False),
    ("IT", "SE", "CG", False),
    ("IT", "SE", "PA", False),
    ("IT", "TE", "DSBDA", False),
    ("IT", "TE", "WAD", False),
    ("IT", "TE", "CNS", False),
    ("IT", "TE", "CC", True),
    ("IT", "TE", "CS", True),
    ("IT", "BE", "SnE", False),
    ("IT", "BE", "DS", False),
    ("IT", "BE", "NLP", True),
    ("IT", "BE", "SC", True),
    ("IT", "BE", "BAI", True),
    ("IT", "BE", "BT", True),
    # AInDS
    ("AInDS", "SE", "STAT", False),
    ("AInDS", "SE", "DSA", False),
    ("AInDS", "SE", "IOT", False),
    ("AInDS", "SE", "MIS", False),
    ("AInDS", "SE", "SE", False),
    ("AInDS", "TE", "DS", False),
    ("AInDS", "TE", "CS", False),
    ("AInDS", "TE", "ANN", False),
    ("AInDS", "TE", "SMA", False),
    # Electrical
    ("Electrical", "SE", "PS-1", False),
    ("Electrical", "SE", "EM-1", False),
    ("Electrical", "SE", "NA", False),
    ("Electrical", "SE", "NMCP", False),
    ("Electrical", "SE", "FMA", False),
    ("Electrical", "TE", "PS-2", False),
    ("Electrical", "TE", "CADEM", False),
    ("Electrical", "TE", "CSE", False),
    ("Electrical", "TE", "EM", False),
    ("Electrical", "TE", "PSD", False),
    ("Electrical", "BE", "SGP", False),
    ("Electrical", "BE", "AEDC", False),
    ("Electrical", "BE", "SG", False),
    ("Electrical", "BE", "IL", False),
    ("Electrical", "BE", "PSD", False),
)

# Route path -> (endpoint_name, department, year, legacy_template_name)
TIMETABLE_ROUTES: tuple[tuple[str, str, str, str, str], ...] = (
    ("/it_se_tt", "it_se_tt", "IT", "SE", "it_se_tt.html"),
    ("/it_te_tt", "it_te_tt", "IT", "TE", "it_te_tt.html"),
    ("/it_be_tt", "it_be_tt", "IT", "BE", "it_be_tt.html"),
    ("/elect_se_tt", "elect_se_tt", "Electrical", "SE", "elect_se_tt.html"),
    ("/elect_te_tt", "elect_te_tt", "Electrical", "TE", "elect_te_tt.html"),
    ("/elect_be_tt", "elect_be_tt", "Electrical", "BE", "elect_be_tt.html"),
    ("/ainds_se_tt", "ainds_se_tt", "AInDS", "SE", "ainds_se_tt.html"),
    ("/ainds_te_tt", "ainds_te_tt", "AInDS", "TE", "ainds_te_tt.html"),
)

LEGACY_BLOCKED_USER_AGENTS: frozenset[str] = frozenset(
    {
        "Linux; Android 10; K",
        "Windows NT 10.0; Win64; x64",
    }
)


def get_timetable_slots(department: str, year: str) -> tuple[str, ...]:
    """Return ordered timetable time slots for a department and year."""
    if department == "IT" and year == "SE":
        return IT_SE_TIME_SLOTS
    if department == "IT" and year in {"TE", "BE"}:
        return EXTENDED_TIME_SLOTS
    return STANDARD_TIME_SLOTS


def get_subjects_by_year(department: str | None) -> dict[str, list[str]]:
    """Return {year: [subject_codes]} from the canonical catalog for a department."""
    grouped: dict[str, list[str]] = defaultdict(list)
    for dept, year, code, _ in SUBJECT_CATALOG:
        if department in DEPARTMENTS:
            if dept == department:
                grouped[year].append(code)
        elif code not in grouped[year]:
            grouped[year].append(code)
    return dict(grouped)


def get_electives_catalog() -> dict[str, dict[str, list[str]]]:
    """Return {department: {year: [elective_codes]}} from the canonical catalog."""
    electives: dict[str, dict[str, list[str]]] = {}
    for dept, year, code, is_elective in SUBJECT_CATALOG:
        if is_elective:
            electives.setdefault(dept, {}).setdefault(year, []).append(code)
    return electives


def get_clickable_subjects(department: str, year: str) -> list[str]:
    """Return subject codes in a department/year eligible for QR attendance."""
    return [
        code
        for dept, yr, code, _ in SUBJECT_CATALOG
        if dept == department and yr == year
    ]
