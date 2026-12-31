"""Detects tables newly introduced in the target schema."""
from __future__ import annotations

from typing import Any


class AddedTableDetector:
    """Identifies tables present in target schema but absent from base schema."""

    def detect(self, base_tables: dict[str, Any], target_tables: dict[str, Any]) -> list[dict[str, Any]]:
        """Return metadata for each added table."""
        base_lower = {k.lower() for k in base_tables}
        added: list[dict[str, Any]] = []
        for tbl_name, tbl in target_tables.items():
            if tbl_name.lower() not in base_lower:
                added.append(
                    {
                        "table_name": tbl_name,
                        "column_count": len(tbl.get("columns", [])),
                        "primary_key": tbl.get("primary_key", []),
                        "foreign_key_count": len(tbl.get("foreign_keys", [])),
                        "columns": tbl.get("columns", []),
                        "severity": "LOW",
                        "is_breaking": False,
                        "is_data_loss": False,
                        "impact_summary": f"New table '{tbl_name}' added with {len(tbl.get('columns', []))} columns.",
                    }
                )
        return sorted(added, key=lambda x: x["table_name"])
