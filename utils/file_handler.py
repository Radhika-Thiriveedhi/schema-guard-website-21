"""Safe file storage, extension checks, and export file creation."""
from __future__ import annotations

from pathlib import Path
from typing import Tuple

from config import Config
from utils.date_utils import timestamp_slug
from utils.security import sanitize_filename


def allowed_file(filename: str) -> bool:
    """Return True if the uploaded filename has a supported schema extension."""
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in Config.ALLOWED_EXTENSIONS


def get_file_extension(filename: str) -> str:
    """Extract normalized lowercase file extension without leading dot."""
    if not filename or "." not in filename:
        return ""
    return filename.rsplit(".", 1)[1].lower()


def save_uploaded_bytes(raw_bytes: bytes, original_name: str, upload_dir: Path | None = None) -> Tuple[str, Path]:
    """Persist validated upload bytes safely inside the uploads folder."""
    target_dir = Path(upload_dir or Config.UPLOAD_FOLDER)
    target_dir.mkdir(parents=True, exist_ok=True)
    safe_name = sanitize_filename(original_name)
    stamped_name = f"{timestamp_slug()}_{safe_name}"
    destination = (target_dir / stamped_name).resolve()
    if target_dir.resolve() not in destination.parents:
        raise ValueError("Resolved upload path escapes upload directory.")
    destination.write_bytes(raw_bytes)
    return safe_name, destination


def save_text_artifact(content: str, filename: str, target_dir: Path) -> Path:
    """Write a generated migration script or report artifact to disk safely."""
    directory = Path(target_dir)
    directory.mkdir(parents=True, exist_ok=True)
    safe_name = sanitize_filename(filename)
    destination = (directory / safe_name).resolve()
    if directory.resolve() not in destination.parents:
        raise ValueError("Resolved artifact path escapes target directory.")
    destination.write_text(content, encoding="utf-8")
    return destination
