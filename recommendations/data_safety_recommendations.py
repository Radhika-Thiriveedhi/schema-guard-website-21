"""Data preservation and backup recommendations for destructive changes."""
from __future__ import annotations

from typing import Any


class DataSafetyRecommendations:
    """Recommends archival, snapshots, and safe conversion buffers for data-loss risks."""

    def suggest(self, data_loss_risks: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Produce targeted data preservation recommendations."""
        recs: list[dict[str, Any]] = []
        for risk in data_loss_risks:
            rtype = risk.get("risk_type")
            tbl = risk.get("table_name", "")
            col = risk.get("element_name", "")
            if rtype == "TABLE_DROP":
                recs.append(
                    {
                        "category": "DATA_SAFETY",
                        "priority": "CRITICAL",
                        "table_name": tbl,
                        "title": f"Archive or rename '{tbl}' instead of immediate DROP TABLE",
                        "recommendation": (
                            f"Export '{tbl}' or rename it to `_archive_{tbl}` during a deprecation window "
                            "before permanently dropping the table."
                        ),
                        "pattern": "Soft Deprecation / Archive",
                    }
                )
            elif rtype == "COLUMN_DROP":
                recs.append(
                    {
                        "category": "DATA_SAFETY",
                        "priority": "HIGH",
                        "table_name": tbl,
                        "title": f"Snapshot '{tbl}.{col}' prior to removal",
                        "recommendation": (
                            f"Take a logical dump of '{tbl}' primary keys and '{col}' values (`CREATE TABLE _bak_{tbl}_{col} AS SELECT ...`) "
                            "so rollback remains possible if an unexpected consumer still needs historical values."
                        ),
                        "pattern": "Column Snapshot Backup",
                    }
                )
            else:
                recs.append(
                    {
                        "category": "DATA_SAFETY",
                        "priority": "HIGH",
                        "table_name": tbl,
                        "title": f"Audit out-of-range values before converting '{tbl}.{col}'",
                        "recommendation": (
                            f"Run a dry-run validation query on '{tbl}.{col}' to identify rows that would truncate or "
                            "fail casting before altering the column type."
                        ),
                        "pattern": "Dual-Column Copy & Cutover",
                    }
                )
        return recs
