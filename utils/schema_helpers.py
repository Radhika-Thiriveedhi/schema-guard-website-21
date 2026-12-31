"""Helper utilities for canonical schema inspection and type normalization."""
from __future__ import annotations

import re
from typing import Any, Optional, Tuple

from utils.constants import INTEGER_BIT_WIDTH, TYPE_FAMILY_MAP

TYPE_PARAM_RE = re.compile(r"^\s*([A-Za-z0-9_ ]+?)\s*(?:\(\s*([0-9]+)\s*(?:,\s*([0-9]+)\s*)?\))?\s*$")


def parse_type_components(raw_type: str) -> dict[str, Any]:
    """Extract canonical type, type family, length, precision, and scale from a SQL type string."""
    cleaned = re.sub(r"\s+", " ", (raw_type or "TEXT").strip())
    upper = cleaned.upper()

    # Strip trailing dialect modifiers such as UNSIGNED or CHARACTER SET
    stripped = re.sub(r"\b(UNSIGNED|SIGNED|ZEROFILL|GENERATED.*)\b", "", upper).strip()
    match = TYPE_PARAM_RE.match(stripped)
    base_raw = (match.group(1) if match else stripped).strip().lower()
    p1 = int(match.group(2)) if match and match.group(2) else None
    p2 = int(match.group(3)) if match and match.group(3) else None

    base_type = TYPE_FAMILY_MAP.get(base_raw, base_raw)
    length = p1 if base_type in ("string", "binary") else None
    precision = p1 if base_type in ("decimal", "float") else None
    scale = p2 if base_type == "decimal" else None

    return {
        "raw_type": cleaned,
        "base_raw": base_raw,
        "canonical_type": cleaned.lower(),
        "base_type": base_type,
        "length": length,
        "precision": precision,
        "scale": scale,
        "bit_width": INTEGER_BIT_WIDTH.get(base_raw),
    }


def format_type_summary(col: dict[str, Any]) -> str:
    """Render a compact, readable type badge string for a column dictionary."""
    raw_type = col.get("raw_type") or col.get("canonical_type") or "TEXT"
    return str(raw_type).upper()


def summarize_schema_counts(normalized_schema: dict[str, Any]) -> dict[str, int]:
    """Compute aggregate counts from a normalized schema dictionary."""
    tables = normalized_schema.get("tables", {})
    table_count = len(tables)
    column_count = sum(len(tbl.get("columns", [])) for tbl in tables.values())
    constraint_count = sum(len(tbl.get("constraints", [])) for tbl in tables.values())
    relationship_count = len(normalized_schema.get("relationships", []))
    return {
        "table_count": table_count,
        "column_count": column_count,
        "constraint_count": constraint_count,
        "relationship_count": relationship_count,
    }


def normalize_identifier(name: str | None) -> str:
    """Normalize a table or column identifier cleanly."""
    if not name:
        return ""
    return str(name).strip().strip('"').strip("`").strip("[]")
