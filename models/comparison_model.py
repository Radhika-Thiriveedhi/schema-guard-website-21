"""Database persistence model for schema comparisons and granular schema changes."""
from __future__ import annotations

import json
from typing import Any, Optional

from database.db import execute_query, query_all, query_one
from utils.date_utils import utc_now_iso


class ComparisonModel:
    """Data access operations for comparisons and schema_changes."""

    @staticmethod
    def list_all(project_id: Optional[int] = None) -> list[dict[str, Any]]:
        """List saved comparisons joined with schema versions and project info."""
        sql = """
            SELECT c.*, p.name AS project_name,
                   bs.version_label AS base_version,
                   ts.version_label AS target_version
            FROM comparisons c
            JOIN projects p ON p.id = c.project_id
            JOIN schemas bs ON bs.id = c.base_schema_id
            JOIN schemas ts ON ts.id = c.target_schema_id
        """
        if project_id is not None:
            return query_all(sql + " WHERE c.project_id = ? ORDER BY c.created_at DESC, c.id DESC", (project_id,))
        return query_all(sql + " ORDER BY c.created_at DESC, c.id DESC")

    @staticmethod
    def get_by_id(comparison_id: int) -> Optional[dict[str, Any]]:
        """Fetch a comparison record with hydrated diff JSON and project/version labels."""
        sql = """
            SELECT c.*, p.name AS project_name,
                   bs.version_label AS base_version, bs.dialect AS base_dialect,
                   ts.version_label AS target_version, ts.dialect AS target_dialect
            FROM comparisons c
            JOIN projects p ON p.id = c.project_id
            JOIN schemas bs ON bs.id = c.base_schema_id
            JOIN schemas ts ON ts.id = c.target_schema_id
            WHERE c.id = ?
        """
        row = query_one(sql, (comparison_id,))
        if row:
            row["diff_summary"] = json.loads(row.get("diff_summary_json") or "{}")
        return row

    @staticmethod
    def create(
        project_id: int,
        base_schema_id: int,
        target_schema_id: int,
        comparison_title: str,
        dialect: str,
        diff_result: dict[str, Any],
        risk_result: dict[str, Any],
    ) -> int:
        """Persist comparison summary and granular schema_changes rows."""
        counts = diff_result.get("counts", {})
        sql = """
            INSERT INTO comparisons (
                project_id, base_schema_id, target_schema_id, comparison_title, dialect,
                total_changes, added_tables_count, deleted_tables_count,
                added_columns_count, deleted_columns_count, modified_columns_count,
                constraint_changes_count, relationship_changes_count,
                overall_risk_score, risk_level, backward_compatible, diff_summary_json, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        comparison_id = execute_query(
            sql,
            (
                project_id,
                base_schema_id,
                target_schema_id,
                comparison_title,
                dialect,
                int(counts.get("total_changes", 0)),
                int(counts.get("added_tables", 0)),
                int(counts.get("deleted_tables", 0)),
                int(counts.get("added_columns", 0)),
                int(counts.get("deleted_columns", 0)),
                int(counts.get("modified_columns", 0)),
                int(counts.get("constraint_changes", 0)),
                int(counts.get("relationship_changes", 0)),
                float(risk_result.get("risk_score", 0.0)),
                risk_result.get("risk_level", "LOW"),
                1 if risk_result.get("compatibility", {}).get("backward_compatible", True) else 0,
                json.dumps(diff_result),
                utc_now_iso(),
            ),
        )
        for item in diff_result.get("change_items", []):
            ComparisonModel.add_change_item(comparison_id, item)
        return comparison_id

    @staticmethod
    def add_change_item(comparison_id: int, item: dict[str, Any]) -> int:
        """Insert a single granular schema change row."""
        sql = """
            INSERT INTO schema_changes (
                comparison_id, change_category, change_type, table_name, element_name,
                before_value, after_value, severity, is_breaking, is_data_loss,
                impact_summary, details_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        return execute_query(
            sql,
            (
                comparison_id,
                item.get("category", "STRUCTURE"),
                item.get("change_type", "MODIFIED"),
                item.get("table_name", ""),
                item.get("element_name", ""),
                str(item.get("before_value", "")),
                str(item.get("after_value", "")),
                item.get("severity", "LOW"),
                1 if item.get("is_breaking", False) else 0,
                1 if item.get("is_data_loss", False) else 0,
                item.get("impact_summary", ""),
                json.dumps(item.get("details", {})),
            ),
        )

    @staticmethod
    def list_changes(comparison_id: int) -> list[dict[str, Any]]:
        """Return all granular change records for a comparison."""
        rows = query_all("SELECT * FROM schema_changes WHERE comparison_id = ? ORDER BY id ASC", (comparison_id,))
        for row in rows:
            row["details"] = json.loads(row.get("details_json") or "{}")
        return rows
