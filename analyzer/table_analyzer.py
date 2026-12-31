"""Table-level structural analyzer."""
from __future__ import annotations

from typing import Any


class TableAnalyzer:
    """Identifies tables and inspects structural readiness properties."""

    def analyze_tables(self, normalized_schema: dict[str, Any]) -> list[dict[str, Any]]:
        """Analyze every table in a normalized schema."""
        results: list[dict[str, Any]] = []
        tables = normalized_schema.get("tables", {})
        relationships = normalized_schema.get("relationships", [])

        for tbl_name, tbl in tables.items():
            cols = tbl.get("columns", [])
            pk_cols = tbl.get("primary_key", [])
            fks = tbl.get("foreign_keys", [])
            indexes = tbl.get("indexes", [])
            inbound = [r for r in relationships if r["target_table"] == tbl_name]
            issues: list[str] = []

            if not pk_cols:
                issues.append(f"Table '{tbl_name}' has no PRIMARY KEY; replication, ORM mapping, and row updates are risky.")
            if not cols:
                issues.append(f"Table '{tbl_name}' defines zero columns.")

            results.append(
                {
                    "table_name": tbl_name,
                    "column_count": len(cols),
                    "primary_key": pk_cols,
                    "has_primary_key": bool(pk_cols),
                    "foreign_key_count": len(fks),
                    "inbound_reference_count": len(inbound),
                    "index_count": len(indexes),
                    "nullable_column_count": sum(1 for c in cols if c.get("nullable", True)),
                    "issues": issues,
                }
            )
        return results
