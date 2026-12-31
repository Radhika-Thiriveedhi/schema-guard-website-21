"""Detects columns dropped from existing tables."""
from __future__ import annotations

from typing import Any


class DeletedColumnDetector:
    """Identifies columns present in base table but dropped in target table."""

    def detect(self, table_name: str, base_cols: dict[str, Any], target_cols: dict[str, Any]) -> list[dict[str, Any]]:
        """Compare column maps for a shared table and return deleted column descriptors."""
        deleted: list[dict[str, Any]] = []
        for col_key, col in base_cols.items():
            if col_key not in target_cols:
                is_pk = bool(col.get("is_primary_key", False))
                severity = "CRITICAL" if is_pk else "HIGH"
                deleted.append(
                    {
                        "table_name": table_name,
                        "column_name": col["name"],
                        "raw_type": col["raw_type"],
                        "was_primary_key": is_pk,
                        "was_nullable": col.get("nullable", True),
                        "severity": severity,
                        "is_breaking": True,
                        "is_data_loss": True,
                        "impact_summary": (
                            f"Column '{table_name}.{col['name']}' ({col['raw_type']}) was deleted; "
                            "applications reading/writing this column will break and stored column data will be lost."
                        ),
                        "column_def": col,
                    }
                )
        return deleted
