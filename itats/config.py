"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
import secrets
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _resolve_secret_key() -> str:
    env_key = os.environ.get("SECRET_KEY", "").strip()
    if env_key:
        return env_key
    if os.environ.get("FLASK_ENV") == "production":
        raise RuntimeError("SECRET_KEY environment variable must be set in production.")

    # Persist an ephemeral dev key under gitignored instance/ so reloader keeps sessions.
    key_file = BASE_DIR / "instance" / ".secret_key"
    key_file.parent.mkdir(parents=True, exist_ok=True)
    if key_file.exists():
        stored = key_file.read_text(encoding="utf-8").strip()
        if stored:
            return stored
    generated = secrets.token_hex(32)
    key_file.write_text(generated, encoding="utf-8")
    return generated


class Config:
    """Default configuration for ITATS."""

    BASE_DIR = BASE_DIR
    SECRET_KEY = _resolve_secret_key()
    DATABASE = os.environ.get("DATABASE", str(BASE_DIR / "students.db"))
    GEMINI_API_KEY = (
        os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""
    ).strip()
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip()
    QR_TOKEN_TTL_SECONDS = int(os.environ.get("QR_TOKEN_TTL_SECONDS", "30"))
    ENFORCE_DEVICE_BINDING = _parse_bool(os.environ.get("ENFORCE_DEVICE_BINDING"), default=True)
    LEGACY_OPERA_CHECK = _parse_bool(os.environ.get("LEGACY_OPERA_CHECK"), default=False)
    LOG_FILE = os.environ.get("LOG_FILE", str(BASE_DIR / "app.log"))

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _parse_bool(os.environ.get("SESSION_COOKIE_SECURE"), default=False)
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)


class TestConfig(Config):
    """Configuration overrides for automated tests."""

    TESTING = True
    SECRET_KEY = "test-secret-key-for-pytest-only"
    GEMINI_API_KEY = ""
    ENFORCE_DEVICE_BINDING = True
    LEGACY_OPERA_CHECK = False
