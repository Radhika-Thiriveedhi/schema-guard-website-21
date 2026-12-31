"""Dialect compatibility and application backward-compatibility analyzer."""
from __future__ import annotations

from typing import Any


class CompatibilityAnalyzer:
    """Evaluates dialect constraints and app compatibility expectations."""

    def analyze_dialect_constraints(self, dialect: str, diff_result: dict[str, Any]) -> list[dict[str, Any]]:
        """Flag database engine-specific migration behaviors (e.g., SQLite ALTER limits)."""
        notes: list[dict[str, Any]] = []
        d = (dialect or "postgres").lower()
        mod_cols = diff_result.get("modified_columns", [])
        del_cols = diff_result.get("deleted_columns", [])
        con_changes = diff_result.get("constraint_changes", [])

        if d == "sqlite":
            if mod_cols:
                notes.append(
                    {
                        "dialect": "sqlite",
                        "severity": "HIGH",
                        "title": "SQLite does not support ALTER COLUMN TYPE or ALTER CONSTRAINT directly",
                        "detail": "Modifying column types or nullability in SQLite requires a 12-step table shadow rebuild (CREATE TEMP -> COPY -> DROP -> RENAME).",
                    }
                )
            if del_cols:
                notes.append(
                    {
                        "dialect": "sqlite",
                        "severity": "MEDIUM",
                        "title": "SQLite DROP COLUMN restrictions",
                        "detail": "SQLite >= 3.35.0 supports DROP COLUMN only if the column is not part of a PRIMARY KEY, UNIQUE constraint, or index.",
                    }
                )
            if con_changes:
                notes.append(
                    {
                        "dialect": "sqlite",
                        "severity": "MEDIUM",
                        "title": "SQLite constraint alteration requires table recreation",
                        "detail": "Adding or dropping foreign keys/unique constraints in SQLite cannot use ALTER TABLE ADD/DROP CONSTRAINT.",
                    }
                )
        elif d == "postgres":
            for mc in mod_cols:
                if mc.get("type_changed"):
                    notes.append(
                        {
                            "dialect": "postgres",
                            "severity": "MEDIUM",
                            "title": f"ACCESS EXCLUSIVE lock during type change on {mc['table_name']}.{mc['column_name']}",
                            "detail": "PostgreSQL ALTER COLUMN TYPE rewrites table heap and acquires ACCESS EXCLUSIVE lock unless widening VARCHAR length.",
                        }
                    )
        elif d == "mysql":
            for mc in mod_cols:
                if mc.get("type_changed") or mc.get("nullability_changed"):
                    notes.append(
                        {
                            "dialect": "mysql",
                            "severity": "MEDIUM",
                            "title": f"MySQL MODIFY COLUMN re-specifies full column attributes on {mc['table_name']}.{mc['column_name']}",
                            "detail": "MySQL ALTER TABLE MODIFY COLUMN replaces all column modifiers; omitted DEFAULT or NOT NULL flags are silently lost.",
                        }
                    )

        return notes
