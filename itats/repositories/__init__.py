"""Repository layer for database persistence."""

from . import attendance_repo, student_repo, teacher_repo, timetable_repo

__all__ = [
    "attendance_repo",
    "student_repo",
    "teacher_repo",
    "timetable_repo",
]
