"""Column-level property analyzer."""
from __future__ import annotations

from typing import Any

from analyzer.data_type_analyzer import DataTypeAnalyzer


class ColumnAnalyzer:
    """Analyzes column nullability, defaults, uniqueness, and type profile."""

    def __init__(self) -> None:
        self.type_analyzer = DataTypeAnalyzer()

    def analyze_table_columns(self, table: dict[str, Any]) -> list[dict[str, Any]]:
        """Analyze all columns belonging to a single normalized table."""
        findings: list[dict[str, Any]] = []
        for col in table.get("columns", []):
            type_meta = self.type_analyzer.inspect_column_type(col)
            notes: list[str] = []
            if not col.get("nullable", True) and not col.get("is_primary_key") and col.get("default_value") is None:
                notes.append("NOT NULL without DEFAULT requires explicit application supply or table backfill.")
            findings.append(
                {
                    "table_name": table["name"],
                    "column_name": col["name"],
                    "type_info": type_meta,
                    "nullable": bool(col.get("nullable", True)),
                    "is_primary_key": bool(col.get("is_primary_key", False)),
                    "is_unique": bool(col.get("is_unique", False)),
                    "default_value": col.get("default_value"),
                    "check_expression": col.get("check_expression"),
                    "notes": notes,
                }
            )
        return findings

    def analyze_schema_columns(self, normalized_schema: dict[str, Any]) -> dict[str, Any]:
        """Analyze columns across the full schema."""
        all_cols: list[dict[str, Any]] = []
        for tbl in normalized_schema.get("tables", {}).values():
            all_cols.extend(self.analyze_table_columns(tbl))
        return {
            "total_columns": len(all_cols),
            "nullable_count": sum(1 for c in all_cols if c["nullable"]),
            "not_null_count": sum(1 for c in all_cols if not c["nullable"]),
            "columns": all_cols,
        }
