import os
import secrets
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlsplit


BACKEND_DIR = Path(__file__).resolve().parent


def _read_bool(name, default=False):
    value = os.getenv(name)
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized not in {"true", "false", "1", "0", "yes", "no"}:
        raise ValueError(f"{name} must be a boolean value.")
    return normalized in {"true", "1", "yes"}


def _read_origins():
    raw_origins = os.getenv(
        "FRONTEND_ORIGINS",
        "http://localhost:5500,http://127.0.0.1:5500",
    )
    origins = []
    for raw_origin in raw_origins.split(","):
        origin = raw_origin.strip().rstrip("/")
        if not origin:
            continue
        parsed = urlsplit(origin)
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.netloc
            or parsed.path
            or parsed.query
            or parsed.fragment
            or parsed.username
            or parsed.password
            or origin == "*"
        ):
            raise ValueError("FRONTEND_ORIGINS must contain exact HTTP(S) origins.")
        origins.append(origin)
    if not origins:
        raise ValueError("FRONTEND_ORIGINS must contain at least one origin.")
    return origins


class Config:
    ENVIRONMENT = os.getenv("AGNIS_ENV", "development").strip().lower()
    DEBUG = _read_bool("FLASK_DEBUG", False)
    SECRET_KEY = os.getenv("SECRET_KEY") or (
        None if ENVIRONMENT == "production" else secrets.token_hex(32)
    )
    FRONTEND_ORIGINS = _read_origins()
    DATABASE_PATH = os.getenv(
        "DATABASE_PATH", str(BACKEND_DIR / "instance" / "agnis.sqlite3")
    )
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_REQUEST_BYTES", "65536"))
    PORT = int(os.getenv("PORT", "5000"))
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-4-hydrogen").strip()
    SESSION_COOKIE_NAME = "agnis_session"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = ENVIRONMENT == "production"
    SESSION_COOKIE_SAMESITE = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    AUTH_RATE_LIMIT = int(os.getenv("AUTH_RATE_LIMIT", "10"))
    TUTOR_RATE_LIMIT = int(os.getenv("TUTOR_RATE_LIMIT", "20"))
