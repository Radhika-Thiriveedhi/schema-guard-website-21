"""Single-schema migration readiness & hygiene analyzer."""
from __future__ import annotations

from typing import Any


class MigrationRiskAnalyzer:
    """Identifies baseline schema hygiene issues before migrations are even planned."""

    def evaluate_baseline_hygiene(self, schema_analysis: dict[str, Any]) -> list[dict[str, Any]]:
        """Compile actionable hygiene warnings from single-schema sub-analyzers."""
        warnings: list[dict[str, Any]] = []

        for tbl in schema_analysis.get("primary_keys", {}).get("tables_without_pk", []):
            warnings.append(
                {
                    "severity": "HIGH",
                    "category": "PRIMARY_KEY",
                    "table_name": tbl,
                    "message": f"Table '{tbl}' lacks a PRIMARY KEY, making online schema migrations and row-level rollbacks hazardous.",
                }
            )

        for orphan in schema_analysis.get("foreign_keys", {}).get("orphaned_foreign_keys", []):
            warnings.append(
                {
                    "severity": "CRITICAL",
                    "category": "ORPHANED_REFERENCE",
                    "table_name": orphan["source_table"],
                    "message": orphan["reason"],
                }
            )

        for mismatch in schema_analysis.get("foreign_keys", {}).get("type_mismatches", []):
            warnings.append(
                {
                    "severity": "HIGH",
                    "category": "FK_TYPE_MISMATCH",
                    "table_name": mismatch["source_table"],
                    "message": (
                        f"Foreign key '{mismatch['source_table']}.{mismatch['source_column']}' ({mismatch['source_type']}) "
                        f"does not match '{mismatch['target_table']}.{mismatch['target_column']}' ({mismatch['target_type']})."
                    ),
                }
            )

        for idx_warn in schema_analysis.get("indexes", {}).get("unindexed_foreign_keys", []):
            warnings.append(
                {
                    "severity": "MEDIUM",
                    "category": "UNINDEXED_FK",
                    "table_name": idx_warn["table_name"],
                    "message": (
                        f"Foreign key column(s) {', '.join(idx_warn['columns'])} on '{idx_warn['table_name']}' "
                        f"referencing '{idx_warn['references_table']}' have no supporting index."
                    ),
                }
            )

        return warnings
