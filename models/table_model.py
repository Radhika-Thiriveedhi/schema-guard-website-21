"""Database persistence model for extracted schema tables."""
from __future__ import annotations

import json
from typing import Any, Optional

from database.db import execute_query, query_all, query_one
from utils.date_utils import utc_now_iso


class TableModel:
    """Data access operations for the tables table."""

    @staticmethod
    def list_by_schema(schema_id: int) -> list[dict[str, Any]]:
        """List all extracted tables for a given schema version."""
        rows = query_all('SELECT * FROM "tables" WHERE schema_id = ? ORDER BY table_name ASC', (schema_id,))
        for row in rows:
            row["primary_key_list"] = json.loads(row.get("primary_key_columns") or "[]")
        return rows

    @staticmethod
    def get_by_id(table_id: int) -> Optional[dict[str, Any]]:
        """Fetch a single table record along with its schema and project info."""
        sql = """
            SELECT t.*, s.version_label, s.project_id, s.dialect, p.name AS project_name
            FROM "tables" t
            JOIN schemas s ON s.id = t.schema_id
            JOIN projects p ON p.id = s.project_id
            WHERE t.id = ?
        """
        row = query_one(sql, (table_id,))
        if row:
            row["primary_key_list"] = json.loads(row.get("primary_key_columns") or "[]")
        return row

    @staticmethod
    def find_across_project(project_id: int, table_name: str) -> list[dict[str, Any]]:
        """Fetch matching table entries across all versions in a project."""
        sql = """
            SELECT t.*, s.version_label, s.created_at AS schema_created_at
            FROM "tables" t
            JOIN schemas s ON s.id = t.schema_id
            WHERE s.project_id = ? AND LOWER(t.table_name) = LOWER(?)
            ORDER BY s.created_at ASC, s.id ASC
        """
        return query_all(sql, (project_id, table_name))

    @staticmethod
    def create(
        schema_id: int,
        table_name: str,
        column_count: int,
        primary_key_columns: list[str],
        foreign_key_count: int,
        index_count: int,
        comment: str = "",
    ) -> int:
        """Insert a normalized table record and return its ID."""
        sql = """
            INSERT INTO "tables" (
                schema_id, table_name, column_count, primary_key_columns,
                has_primary_key, foreign_key_count, index_count, comment, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        return execute_query(
            sql,
            (
                schema_id,
                table_name,
                column_count,
                json.dumps(primary_key_columns),
                1 if primary_key_columns else 0,
                foreign_key_count,
                index_count,
                comment,
                utc_now_iso(),
            ),
        )
