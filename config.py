"""Application configuration for SchemaGuard."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    """Base configuration shared across environments."""

    APP_NAME = "SchemaGuard"
    APP_TAGLINE = "Database Schema Change Risk & Migration Impact Analyzer"
    SECRET_KEY = os.environ.get("SCHEMAGUARD_SECRET_KEY", "schemaguard-dev-local-key-change-in-prod")

    INSTANCE_DIR = BASE_DIR / "instance"
    DATABASE_PATH = Path(os.environ.get("SCHEMAGUARD_DB_PATH", str(INSTANCE_DIR / "schemaguard.db")))
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{DATABASE_PATH}"

    UPLOAD_FOLDER = BASE_DIR / "uploads"
    GENERATED_MIGRATIONS_FOLDER = BASE_DIR / "generated_migrations"
    GENERATED_REPORTS_FOLDER = BASE_DIR / "generated_reports"
    SAMPLE_DATA_FOLDER = BASE_DIR / "sample_data"

    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB max upload limit
    MAX_SCHEMA_TEXT_CHARS = 500_000
    ALLOWED_EXTENSIONS = {"sql", "json", "csv", "db", "sqlite", "sqlite3"}
    SUPPORTED_DIALECTS = ("sqlite", "postgres", "mysql", "tsql", "generic")

    AUTO_SEED_DEMO = os.environ.get("SCHEMAGUARD_AUTO_SEED", "1") == "1"
    DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"
    TESTING = False


class TestConfig(Config):
    """Configuration tailored for automated Pytest runs."""

    TESTING = True
    AUTO_SEED_DEMO = False
