"""Flask application factory for ITATS."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

from flask import Flask

from .cli import register_cli
from .config import Config
from .db import close_db, init_schema, open_connection, seed_reference_data
from .routes import register_routes

ROOT_DIR = Path(__file__).resolve().parent.parent


def _configure_logging(app: Flask) -> None:
    if app.config.get("TESTING"):
        return

    log_path = Path(app.config["LOG_FILE"])
    log_path.parent.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(log_path, maxBytes=100_000, backupCount=3)
    handler.setLevel(logging.INFO)
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s")
    )
    if not any(isinstance(h, RotatingFileHandler) for h in app.logger.handlers):
        app.logger.addHandler(handler)
    app.logger.setLevel(logging.INFO)


def _needs_bootstrap(conn) -> bool:
    table = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'departments'"
    ).fetchone()
    if table is None:
        return True
    row = conn.execute("SELECT COUNT(*) FROM departments").fetchone()
    return row is None or int(row[0]) == 0


def create_app(config_override: type[Any] | dict[str, Any] | None = None) -> Flask:
    """Create and configure the ITATS Flask application."""
    app = Flask(
        __name__,
        template_folder=str(ROOT_DIR / "templates"),
        static_folder=str(ROOT_DIR / "static"),
    )
    app.config.from_object(Config)

    if isinstance(config_override, dict):
        app.config.update(config_override)
    elif config_override is not None:
        app.config.from_object(config_override)

    _configure_logging(app)
    app.teardown_appcontext(close_db)

    if not app.config.get("SKIP_DB_BOOTSTRAP"):
        conn = open_connection(app.config["DATABASE"])
        try:
            if _needs_bootstrap(conn):
                init_schema(conn)
                seed_reference_data(conn)
        finally:
            conn.close()

    register_routes(app)
    register_cli(app)
    return app
