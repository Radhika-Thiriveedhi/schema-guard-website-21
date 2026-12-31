"""Database persistence model for table and column constraints."""
from __future__ import annotations

import json
from typing import Any

from database.db import execute_query, query_all


class ConstraintModel:
    """Data access operations for the constraints table."""

    @staticmethod
    def list_by_table(table_id: int) -> list[dict[str, Any]]:
        """List all constraints associated with a table."""
        rows = query_all("SELECT * FROM constraints WHERE table_id = ? ORDER BY constraint_type ASC", (table_id,))
        for row in rows:
            row["columns"] = json.loads(row.get("columns_json") or "[]")
            row["references_columns"] = json.loads(row.get("references_columns_json") or "[]")
        return rows

    @staticmethod
    def list_by_schema(schema_id: int) -> list[dict[str, Any]]:
        """List all constraints across a schema."""
        sql = """
            SELECT c.*, t.table_name
            FROM constraints c
            JOIN "tables" t ON t.id = c.table_id
            WHERE c.schema_id = ?
            ORDER BY t.table_name ASC, c.constraint_type ASC
        """
        rows = query_all(sql, (schema_id,))
        for row in rows:
            row["columns"] = json.loads(row.get("columns_json") or "[]")
            row["references_columns"] = json.loads(row.get("references_columns_json") or "[]")
        return rows

    @staticmethod
    def create(table_id: int, schema_id: int, constraint: dict[str, Any]) -> int:
        """Persist a constraint entry."""
        sql = """
            INSERT INTO constraints (
                table_id, schema_id, constraint_name, constraint_type, columns_json,
                references_table, references_columns_json, on_delete_action,
                on_update_action, definition
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        return execute_query(
            sql,
            (
                table_id,
                schema_id,
                constraint.get("name", "unnamed_constraint"),
                constraint.get("type", "CHECK"),
                json.dumps(constraint.get("columns", [])),
                constraint.get("references_table"),
                json.dumps(constraint.get("references_columns", [])),
                constraint.get("on_delete"),
                constraint.get("on_update"),
                constraint.get("expression") or "",
            ),
        )
