"""Domain constants for departments, years, subjects, and timetable routing."""

from __future__ import annotations

DEPARTMENTS: tuple[str, ...] = ("IT", "AInDS", "Electrical")

DEPARTMENT_NAMES: dict[str, str] = {
    "IT": "Information Technology",
    "AInDS": "Artificial Intelligence & Data Science",
    "Electrical": "Electrical Engineering",
}

YEARS: tuple[str, ...] = ("SE", "TE", "BE")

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

# Route path -> (endpoint_name, department, year, template_name)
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
