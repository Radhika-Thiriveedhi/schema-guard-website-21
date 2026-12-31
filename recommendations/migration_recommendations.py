"""Zero-downtime migration strategy recommendations."""
from __future__ import annotations

from typing import Any


class MigrationRecommendations:
    """Recommends expand/contract and lock-safe migration workflows."""

    def suggest(self, diff_result: dict[str, Any], dialect: str = "postgres") -> list[dict[str, Any]]:
        """Generate phased migration strategy advice."""
        recs: list[dict[str, Any]] = []

        for dc in diff_result.get("deleted_columns", []):
            recs.append(
                {
                    "category": "ZERO_DOWNTIME",
                    "priority": "HIGH",
                    "table_name": dc["table_name"],
                    "title": f"Use Expand/Contract before dropping '{dc['table_name']}.{dc['column_name']}'",
                    "recommendation": (
                        f"Deploy application release removing all reads/writes to '{dc['column_name']}' first, "
                        "verify query logs are silent for one release cycle, and only then drop the column."
                    ),
                    "pattern": "Expand / Contract",
                }
            )

        for ac in diff_result.get("added_columns", []):
            if ac.get("unsafe_not_null"):
                recs.append(
                    {
                        "category": "MIGRATION_SAFETY",
                        "priority": "HIGH",
                        "table_name": ac["table_name"],
                        "title": f"Stage NOT NULL addition for '{ac['table_name']}.{ac['column_name']}'",
                        "recommendation": (
                            "Add the column as NULLABLE or with a safe DEFAULT first, backfill existing rows in "
                            "small batches, deploy writers populating the column, then enforce NOT NULL."
                        ),
                        "pattern": "3-Step Nullability Rollout",
                    }
                )

        if dialect == "sqlite" and (diff_result.get("modified_columns") or diff_result.get("constraint_changes")):
            recs.append(
                {
                    "category": "DIALECT_EXECUTION",
                    "priority": "MEDIUM",
                    "table_name": "*",
                    "title": "Wrap SQLite table rebuilds inside an explicit transaction",
                    "recommendation": (
                        "SQLite cannot alter column types in place. Use `PRAGMA foreign_keys=OFF; BEGIN TRANSACTION; ... COMMIT;` "
                        "with a shadow table copy and verify `PRAGMA foreign_key_check` afterward."
                    ),
                    "pattern": "SQLite Shadow Rebuild",
                }
            )

        return recs
