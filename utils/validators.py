"""Input validation helpers for projects, uploads, dialects, and file limits."""
from __future__ import annotations

from typing import Tuple

from config import Config
from utils.constants import SUPPORTED_DIALECTS, SUPPORTED_FORMATS


def validate_dialect(dialect: str | None) -> str:
    """Validate and normalize the selected SQL dialect."""
    normalized = (dialect or "postgres").strip().lower()
    aliases = {
        "postgresql": "postgres",
        "pg": "postgres",
        "sqlite3": "sqlite",
        "mssql": "tsql",
        "sqlserver": "tsql",
        "ansi": "generic",
    }
    normalized = aliases.get(normalized, normalized)
    if normalized not in SUPPORTED_DIALECTS:
        raise ValueError(f"Unsupported SQL dialect '{dialect}'. Choose from: {', '.join(SUPPORTED_DIALECTS)}")
    return normalized


def validate_source_format(source_format: str | None) -> str:
    """Validate and normalize schema input format."""
    normalized = (source_format or "sql").strip().lower()
    if normalized in ("db", "sqlite", "sqlite3"):
        normalized = "database"
    if normalized not in SUPPORTED_FORMATS:
        raise ValueError(f"Unsupported schema format '{source_format}'. Choose from: {', '.join(SUPPORTED_FORMATS)}")
    return normalized


def validate_upload_size(raw_bytes: bytes) -> None:
    """Enforce upload file size limits."""
    if not raw_bytes:
        raise ValueError("Uploaded file is empty.")
    if len(raw_bytes) > Config.MAX_CONTENT_LENGTH:
        mb = Config.MAX_CONTENT_LENGTH // (1024 * 1024)
        raise ValueError(f"Uploaded file exceeds the {mb} MB safety limit.")


def validate_schema_text(text: str) -> str:
    """Ensure pasted or uploaded schema text is non-empty and within safe size limits."""
    cleaned = (text or "").strip()
    if not cleaned:
        raise ValueError("Schema content cannot be empty.")
    if len(cleaned) > Config.MAX_SCHEMA_TEXT_CHARS:
        raise ValueError("Schema text exceeds the maximum allowed character limit.")
    return cleaned


def validate_project_payload(name: str, dialect: str) -> Tuple[str, str]:
    """Validate project creation fields."""
    cleaned_name = (name or "").strip()
    if len(cleaned_name) < 2 or len(cleaned_name) > 80:
        raise ValueError("Project name must be between 2 and 80 characters.")
    valid_dialect = validate_dialect(dialect)
    return cleaned_name, valid_dialect
