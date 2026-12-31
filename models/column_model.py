"""Database persistence model for extracted table columns."""
from __future__ import annotations

from typing import Any

from database.db import execute_query, query_all


class ColumnModel:
    """Data access operations for the columns table."""

    @staticmethod
    def list_by_table(table_id: int) -> list[dict[str, Any]]:
        """Return ordered columns belonging to a table."""
        return query_all(
            'SELECT * FROM "columns" WHERE table_id = ? ORDER BY ordinal_position ASC, id ASC',
            (table_id,),
        )

    @staticmethod
    def list_by_schema(schema_id: int) -> list[dict[str, Any]]:
        """Return all columns across every table in a schema."""
        sql = """
            SELECT c.*, t.table_name
            FROM "columns" c
            JOIN "tables" t ON t.id = c.table_id
            WHERE c.schema_id = ?
            ORDER BY t.table_name ASC, c.ordinal_position ASC
        """
        return query_all(sql, (schema_id,))

    @staticmethod
    def create(table_id: int, schema_id: int, column: dict[str, Any]) -> int:
        """Insert a normalized column record."""
        sql = """
            INSERT INTO "columns" (
                table_id, schema_id, column_name, raw_type, canonical_type, base_type,
                length, precision_val, scale_val, is_nullable, is_primary_key, is_unique,
                is_auto_increment, default_value, check_expression, ordinal_position
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        return execute_query(
            sql,
            (
                table_id,
                schema_id,
                column.get("name", ""),
                column.get("raw_type", "TEXT"),
                column.get("canonical_type", "text"),
                column.get("base_type", "text"),
                column.get("length"),
                column.get("precision"),
                column.get("scale"),
                1 if column.get("nullable", True) else 0,
                1 if column.get("is_primary_key", False) else 0,
                1 if column.get("is_unique", False) else 0,
                1 if column.get("is_auto_increment", False) else 0,
                column.get("default_value"),
                column.get("check_expression"),
                int(column.get("ordinal_position", 0)),
            ),
        )
