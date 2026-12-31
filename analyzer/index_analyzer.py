"""Index coverage and unindexed foreign-key analyzer."""
from __future__ import annotations

from typing import Any


class IndexAnalyzer:
    """Inspects index declarations and flags foreign keys lacking supporting indexes."""

    def analyze(self, normalized_schema: dict[str, Any]) -> dict[str, Any]:
        """Analyze index coverage across every table."""
        tables = normalized_schema.get("tables", {})
        unindexed_fks: list[dict[str, Any]] = []
        total_indexes = 0

        for tbl_name, tbl in tables.items():
            indexes = tbl.get("indexes", [])
            total_indexes += len(indexes)
            indexed_leading_cols: set[str] = set()

            for pk_col in tbl.get("primary_key", [])[:1]:
                indexed_leading_cols.add(pk_col)
            for idx in indexes:
                cols = idx.get("columns", [])
                if cols:
                    indexed_leading_cols.add(cols[0])
            for c in tbl.get("constraints", []):
                if c.get("type") == "UNIQUE" and c.get("columns"):
                    indexed_leading_cols.add(c["columns"][0])

            for fk in tbl.get("foreign_keys", []):
                fk_cols = fk.get("columns", [])
                if fk_cols and fk_cols[0] not in indexed_leading_cols:
                    unindexed_fks.append(
                        {
                            "table_name": tbl_name,
                            "columns": fk_cols,
                            "constraint_name": fk["name"],
                            "references_table": fk["references_table"],
                        }
                    )

        return {
            "total_indexes": total_indexes,
            "unindexed_foreign_keys": unindexed_fks,
        }
