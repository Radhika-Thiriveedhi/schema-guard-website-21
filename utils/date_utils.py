"""Date and timestamp formatting utilities."""
from datetime import datetime, timezone


def utc_now_iso() -> str:
    """Return current UTC timestamp formatted as an ISO-8601 string."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def format_display_date(iso_str: str | None) -> str:
    """Convert an ISO-8601 UTC timestamp into a clean human-readable format."""
    if not iso_str:
        return "—"
    try:
        cleaned = str(iso_str).replace("Z", "+00:00")
        dt = datetime.fromisoformat(cleaned)
        return dt.strftime("%b %d, %Y · %H:%M UTC")
    except ValueError:
        return str(iso_str)


def timestamp_slug() -> str:
    """Return a filesystem-safe UTC timestamp slug."""
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
