"""Detects columns added to existing tables."""
from __future__ import annotations

from typing import Any


class AddedColumnDetector:
    """Identifies newly added columns and flags unsafe NOT NULL additions without defaults."""

    def detect(self, table_name: str, base_cols: dict[str, Any], target_cols: dict[str, Any]) -> list[dict[str, Any]]:
        """Compare column maps for a shared table and return added column descriptors."""
        added: list[dict[str, Any]] = []
        for col_key, col in target_cols.items():
            if col_key not in base_cols:
                is_not_null = not col.get("nullable", True)
                has_default = col.get("default_value") is not None
                is_pk = bool(col.get("is_primary_key", False))
                unsafe_not_null = is_not_null and not has_default and not is_pk
                severity = "HIGH" if unsafe_not_null else "LOW"
                impact = (
                    f"Added NOT NULL column '{table_name}.{col['name']}' ({col['raw_type']}) without a DEFAULT value; "
                    "existing rows and legacy INSERT statements omitting this column will fail."
                    if unsafe_not_null
                    else f"Added column '{table_name}.{col['name']}' ({col['raw_type']})."
                )
                added.append(
                    {
                        "table_name": table_name,
                        "column_name": col["name"],
                        "raw_type": col["raw_type"],
                        "nullable": col["nullable"],
                        "default_value": col.get("default_value"),
                        "is_unique": col.get("is_unique", False),
                        "unsafe_not_null": unsafe_not_null,
                        "severity": severity,
                        "is_breaking": unsafe_not_null,
                        "is_data_loss": False,
                        "impact_summary": impact,
                        "column_def": col,
                    }
                )
        return added
