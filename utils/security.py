"""Security, sanitization, and content-hashing helpers."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

SAFE_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]*$")


def compute_checksum(content: str) -> str:
    """Compute a SHA-256 hex digest for schema content deduplication and auditing."""
    return hashlib.sha256((content or "").encode("utf-8")).hexdigest()


def slugify(value: str) -> str:
    """Convert arbitrary text into a lowercase URL-safe slug."""
    text = (value or "").strip().lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-") or "project"


def sanitize_filename(filename: str) -> str:
    """Strip path traversal segments and unsafe characters from uploaded filenames."""
    base = Path(filename or "schema.sql").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._")
    return cleaned or "schema_upload.txt"


def is_safe_identifier(identifier: str) -> bool:
    """Validate whether a table or column identifier contains only safe characters."""
    return bool(identifier and SAFE_IDENTIFIER_RE.match(identifier))


def quote_identifier(identifier: str, dialect: str = "postgres") -> str:
    """Safely quote a SQL identifier according to the target dialect."""
    clean = (identifier or "").replace('"', "").replace("`", "").strip()
    if dialect == "mysql":
        return f"`{clean}`"
    if dialect == "tsql":
        return f"[{clean}]"
    if is_safe_identifier(clean) and clean.lower() == clean:
        return clean
    return f'"{clean}"'
