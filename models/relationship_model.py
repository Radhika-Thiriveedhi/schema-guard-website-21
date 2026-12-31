"""Database persistence model for table relationships (foreign key edges)."""
from __future__ import annotations

import json
from typing import Any

from database.db import execute_query, query_all


class RelationshipModel:
    """Data access operations for the relationships table."""

    @staticmethod
    def list_by_schema(schema_id: int) -> list[dict[str, Any]]:
        """List all foreign key relationships in a schema."""
        rows = query_all(
            "SELECT * FROM relationships WHERE schema_id = ? ORDER BY source_table ASC, target_table ASC",
            (schema_id,),
        )
        for row in rows:
            row["source_columns"] = json.loads(row.get("source_columns_json") or "[]")
            row["target_columns"] = json.loads(row.get("target_columns_json") or "[]")
        return rows

    @staticmethod
    def create(schema_id: int, relationship: dict[str, Any]) -> int:
        """Persist a table relationship edge."""
        sql = """
            INSERT INTO relationships (
                schema_id, constraint_name, source_table, source_columns_json,
                target_table, target_columns_json, cardinality,
                on_delete_action, on_update_action, is_orphaned
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        return execute_query(
            sql,
            (
                schema_id,
                relationship.get("constraint_name", "fk_rel"),
                relationship.get("source_table", ""),
                json.dumps(relationship.get("source_columns", [])),
                relationship.get("target_table", ""),
                json.dumps(relationship.get("target_columns", [])),
                relationship.get("cardinality", "many-to-one"),
                relationship.get("on_delete", "NO ACTION") or "NO ACTION",
                relationship.get("on_update", "NO ACTION") or "NO ACTION",
                1 if relationship.get("is_orphaned", False) else 0,
            ),
        )
