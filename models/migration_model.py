"""Database persistence model for generated migration & rollback SQL previews."""
from __future__ import annotations

import json
from typing import Any, Optional

from database.db import execute_query, query_all, query_one
from utils.date_utils import utc_now_iso


class MigrationModel:
    """Data access operations for the migration_scripts table."""

    @staticmethod
    def get_latest_by_comparison(comparison_id: int) -> Optional[dict[str, Any]]:
        """Return the most recent generated migration script for a comparison."""
        row = query_one(
            "SELECT * FROM migration_scripts WHERE comparison_id = ? ORDER BY id DESC LIMIT 1",
            (comparison_id,),
        )
        if row:
            row["validation_notes"] = json.loads(row.get("validation_notes_json") or "[]")
            row["rollback_notes"] = json.loads(row.get("rollback_notes_json") or "[]")
        return row

    @staticmethod
    def list_all() -> list[dict[str, Any]]:
        """List generated migration scripts joined with comparison info."""
        sql = """
            SELECT m.*, c.comparison_title, c.risk_level, p.name AS project_name
            FROM migration_scripts m
            JOIN comparisons c ON c.id = m.comparison_id
            JOIN projects p ON p.id = c.project_id
            ORDER BY m.created_at DESC, m.id DESC
        """
        return query_all(sql)

    @staticmethod
    def create(
        comparison_id: int,
        dialect: str,
        forward_sql: str,
        rollback_sql: str,
        is_valid_syntax: bool,
        validation_notes: list[Any],
        rollback_feasibility: str,
        rollback_notes: list[Any],
        file_path: str = "",
        rollback_file_path: str = "",
    ) -> int:
        """Persist generated migration preview metadata."""
        sql = """
            INSERT INTO migration_scripts (
                comparison_id, dialect, forward_sql, rollback_sql, is_valid_syntax,
                validation_notes_json, rollback_feasibility, rollback_notes_json,
                file_path, rollback_file_path, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        return execute_query(
            sql,
            (
                comparison_id,
                dialect,
                forward_sql,
                rollback_sql,
                1 if is_valid_syntax else 0,
                json.dumps(validation_notes),
                rollback_feasibility,
                json.dumps(rollback_notes),
                file_path,
                rollback_file_path,
                utc_now_iso(),
            ),
        )
