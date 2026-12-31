"""Database persistence model for uploaded schema versions."""
from __future__ import annotations

import json
from typing import Any, Optional

from database.db import execute_query, query_all, query_one
from utils.date_utils import utc_now_iso


class SchemaModel:
    """Data access operations for the schemas table."""

    @staticmethod
    def list_all(project_id: Optional[int] = None) -> list[dict[str, Any]]:
        """List schema versions optionally filtered by project."""
        base_sql = """
            SELECT s.*, p.name AS project_name, p.slug AS project_slug
            FROM schemas s
            JOIN projects p ON p.id = s.project_id
        """
        if project_id is not None:
            return query_all(base_sql + " WHERE s.project_id = ? ORDER BY s.created_at DESC, s.id DESC", (project_id,))
        return query_all(base_sql + " ORDER BY s.created_at DESC, s.id DESC")

    @staticmethod
    def list_for_project_chronological(project_id: int) -> list[dict[str, Any]]:
        """Return schemas for a project in chronological order for version history timelines."""
        sql = """
            SELECT s.*, p.name AS project_name
            FROM schemas s
            JOIN projects p ON p.id = s.project_id
            WHERE s.project_id = ?
            ORDER BY s.created_at ASC, s.id ASC
        """
        return query_all(sql, (project_id,))

    @staticmethod
    def get_by_id(schema_id: int) -> Optional[dict[str, Any]]:
        """Fetch a schema record with parent project context."""
        sql = """
            SELECT s.*, p.name AS project_name, p.slug AS project_slug
            FROM schemas s
            JOIN projects p ON p.id = s.project_id
            WHERE s.id = ?
        """
        row = query_one(sql, (schema_id,))
        if row:
            row["normalized"] = json.loads(row.get("normalized_json") or "{}")
            row["warnings"] = json.loads(row.get("parse_warnings") or "[]")
        return row

    @staticmethod
    def get_by_project_and_version(project_id: int, version_label: str) -> Optional[dict[str, Any]]:
        """Check whether a version label already exists for a project."""
        return query_one(
            "SELECT * FROM schemas WHERE project_id = ? AND version_label = ?",
            (project_id, version_label.strip()),
        )

    @staticmethod
    def create(
        project_id: int,
        version_label: str,
        source_format: str,
        dialect: str,
        raw_content: str,
        normalized_schema: dict[str, Any],
        checksum: str,
        file_name: str = "",
        file_path: str = "",
        notes: str = "",
    ) -> int:
        """Persist a new schema version snapshot and return its ID."""
        meta = normalized_schema.get("metadata", {})
        warnings = normalized_schema.get("parse_warnings", [])
        sql = """
            INSERT INTO schemas (
                project_id, version_label, source_format, dialect, file_name, file_path,
                raw_content, normalized_json, checksum, table_count, column_count,
                constraint_count, relationship_count, parse_warnings, notes, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        return execute_query(
            sql,
            (
                project_id,
                version_label.strip(),
                source_format,
                dialect,
                file_name,
                file_path,
                raw_content,
                json.dumps(normalized_schema),
                checksum,
                int(meta.get("table_count", len(normalized_schema.get("tables", {})))),
                int(meta.get("column_count", 0)),
                int(meta.get("constraint_count", 0)),
                int(meta.get("relationship_count", len(normalized_schema.get("relationships", [])))),
                json.dumps(warnings),
                notes.strip(),
                utc_now_iso(),
            ),
        )

    @staticmethod
    def delete(schema_id: int) -> None:
        """Delete a schema version."""
        execute_query("DELETE FROM schemas WHERE id = ?", (schema_id,))
