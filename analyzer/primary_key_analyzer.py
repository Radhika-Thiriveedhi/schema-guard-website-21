"""Primary key integrity analyzer."""
from __future__ import annotations

from typing import Any


class PrimaryKeyAnalyzer:
    """Evaluates primary key design and missing primary keys."""

    def analyze(self, normalized_schema: dict[str, Any]) -> dict[str, Any]:
        """Inspect primary keys across all tables."""
        tables = normalized_schema.get("tables", {})
        missing_pk: list[str] = []
        composite_pk: list[dict[str, Any]] = []
        single_pk: list[dict[str, Any]] = []

        for tbl_name, tbl in tables.items():
            pk = tbl.get("primary_key", [])
            if not pk:
                missing_pk.append(tbl_name)
            elif len(pk) > 1:
                composite_pk.append({"table_name": tbl_name, "columns": pk})
            else:
                single_pk.append({"table_name": tbl_name, "columns": pk})

        return {
            "tables_with_pk": len(single_pk) + len(composite_pk),
            "tables_without_pk": missing_pk,
            "composite_primary_keys": composite_pk,
            "single_primary_keys": single_pk,
        }
