"""Detects tables removed between base and target schemas."""
from __future__ import annotations

from typing import Any


class DeletedTableDetector:
    """Identifies tables present in base schema but missing from target schema."""

    def detect(self, base_tables: dict[str, Any], target_tables: dict[str, Any]) -> list[dict[str, Any]]:
        """Return metadata and severity for each dropped table."""
        target_lower = {k.lower() for k in target_tables}
        deleted: list[dict[str, Any]] = []
        for tbl_name, tbl in base_tables.items():
            if tbl_name.lower() not in target_lower:
                deleted.append(
                    {
                        "table_name": tbl_name,
                        "column_count": len(tbl.get("columns", [])),
                        "columns": tbl.get("columns", []),
                        "severity": "CRITICAL",
                        "is_breaking": True,
                        "is_data_loss": True,
                        "impact_summary": (
                            f"Table '{tbl_name}' was removed; all queries, foreign keys, and stored rows in "
                            f"'{tbl_name}' will fail or be permanently lost."
                        ),
                    }
                )
        return sorted(deleted, key=lambda x: x["table_name"])
