"""JSON schema input validation helpers."""
from __future__ import annotations

import json
from typing import Any


def validate_json_schema(json_text: str) -> dict[str, Any]:
    """Validate JSON schema payload shape before normalization."""
    errors: list[str] = []
    warnings: list[str] = []

    try:
        payload = json.loads(json_text)
    except json.JSONDecodeError as exc:
        return {
            "is_valid": False,
            "errors": [f"Invalid JSON syntax at line {exc.lineno}, column {exc.colno}: {exc.msg}"],
            "warnings": [],
            "data": None,
        }

    if not isinstance(payload, dict):
        errors.append("Top-level JSON schema definition must be an object.")
        return {"is_valid": False, "errors": errors, "warnings": warnings, "data": None}

    tables = payload.get("tables")
    if tables is None:
        errors.append("JSON schema must include a 'tables' key (object or array of table definitions).")
    elif not isinstance(tables, (dict, list)):
        errors.append("'tables' must be either a dictionary keyed by table name or a list of table objects.")
    elif len(tables) == 0:
        warnings.append("JSON schema contains an empty 'tables' collection.")

    return {
        "is_valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "data": payload,
    }
