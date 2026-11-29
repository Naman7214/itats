"""Flask CLI commands for database initialization, seeding, and user management."""

from __future__ import annotations

import click
from flask import Flask, current_app
from werkzeug.security import generate_password_hash

from itats.db import init_schema, open_connection, seed_reference_data
from itats.repositories import student_repo, teacher_repo
from itats.utils.constants import DEPARTMENTS, YEARS


def register_cli(app: Flask) -> None:
    """Register administrative CLI commands on the Flask app."""

    @app.cli.command("init-db")
    @click.option(
        "--seed/--no-seed",
        default=True,
        help="Seed reference departments and schedules.",
    )
    def init_db_command(seed: bool) -> None:
        """Initialize the normalized database schema."""
        conn = open_connection(current_app.config["DATABASE"])
        try:
            init_schema(conn)
            if seed:
                counts = seed_reference_data(conn)
                click.echo(f"Database initialized and seeded: {counts}")
            else:
                click.echo("Database schema initialized.")
        finally:
            conn.close()

    @app.cli.command("seed-db")
    def seed_db_command() -> None:
        """Seed departments, subjects, and timetable entries idempotently."""
        conn = open_connection(current_app.config["DATABASE"])
        try:
            init_schema(conn)
            counts = seed_reference_data(conn)
            click.echo(f"Seeded reference data: {counts}")
        finally:
            conn.close()

    @app.cli.command("clear-students")
    @click.confirmation_option(prompt="Delete all student and attendance records?")
    def clear_students_command() -> None:
        """Clear all students, elective enrollments, and cascaded attendance records."""
        conn = open_connection(current_app.config["DATABASE"])
        try:
            deleted = student_repo.clear_all_students(conn)
            conn.execute("DELETE FROM lecture_sessions")
            conn.execute("DELETE FROM qr_tokens")
            conn.commit()
            click.echo(f"Cleared {deleted} students and all attendance/QR session data.")
        finally:
            conn.close()

    @app.cli.command("clear-device")
    @click.argument("roll_no")
    def clear_device_command(roll_no: str) -> None:
        """Clear bound device_name for a student roll number."""
        conn = open_connection(current_app.config["DATABASE"])
        try:
            ok = student_repo.clear_device_name(conn, roll_no.strip().upper())
            click.echo("Device cleared." if ok else "Student not found.")
        finally:
            conn.close()

    @app.cli.command("create-student")
    @click.option("--roll-no", prompt=True)
    @click.option("--name", prompt=True)
    @click.option("--department", type=click.Choice(DEPARTMENTS), prompt=True)
    @click.option("--year", type=click.Choice(YEARS), prompt=True)
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    @click.option("--elective", "electives", multiple=True, help="Optional elective subject code.")
    def create_student_command(
        roll_no: str,
        name: str,
        department: str,
        year: str,
        password: str,
        electives: tuple[str, ...],
    ) -> None:
        """Create a student account with a salted password hash."""
        conn = open_connection(current_app.config["DATABASE"])
        try:
            student_id = student_repo.create_student(
                conn,
                roll_no=roll_no.strip().upper(),
                name=name.strip().upper(),
                password_hash=generate_password_hash(password),
                department=department,
                year=year,
            )
            if electives:
                student_repo.assign_electives(conn, student_id, department, year, list(electives))
            click.echo(f"Created student {roll_no.strip().upper()} (id={student_id}).")
        finally:
            conn.close()

    @app.cli.command("create-teacher")
    @click.option("--username", prompt=True)
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    @click.option("--department", type=click.Choice(DEPARTMENTS), default=None)
    @click.option("--acronym", default=None)
    @click.option("--teacher-code", type=int, default=None)
    @click.option("--super-admin", is_flag=True, default=False)
    def create_teacher_command(
        username: str,
        password: str,
        department: str | None,
        acronym: str | None,
        teacher_code: int | None,
        super_admin: bool,
    ) -> None:
        """Create a teacher or super-admin account with a salted password hash."""
        conn = open_connection(current_app.config["DATABASE"])
        try:
            teacher_id = teacher_repo.create_teacher(
                conn,
                username=username.strip(),
                password_hash=generate_password_hash(password),
                department=department,
                acronym=acronym.strip() if acronym else None,
                teacher_code=teacher_code,
                is_super_admin=super_admin,
            )
            click.echo(f"Created teacher {username.strip()} (id={teacher_id}).")
        finally:
            conn.close()
