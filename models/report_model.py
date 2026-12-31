"""Database persistence model for exported analysis reports and history log."""
from __future__ import annotations

import json
from typing import Any, Optional

from database.db import execute_query, query_all, query_one
from utils.date_utils import utc_now_iso


class ReportModel:
    """Data access operations for reports and analysis_history tables."""

    @staticmethod
    def list_all() -> list[dict[str, Any]]:
        """List all generated reports with comparison and project labels."""
        sql = """
            SELECT r.*, c.comparison_title, c.risk_level, c.overall_risk_score, p.name AS project_name
            FROM reports r
            JOIN comparisons c ON c.id = r.comparison_id
            JOIN projects p ON p.id = c.project_id
            ORDER BY r.created_at DESC, r.id DESC
        """
        rows = query_all(sql)
        for row in rows:
            row["summary"] = json.loads(row.get("summary_json") or "{}")
        return rows

    @staticmethod
    def get_by_id(report_id: int) -> Optional[dict[str, Any]]:
        """Fetch a single report record."""
        sql = """
            SELECT r.*, c.comparison_title, c.risk_level, c.overall_risk_score,
                   c.base_schema_id, c.target_schema_id, p.name AS project_name
            FROM reports r
            JOIN comparisons c ON c.id = r.comparison_id
            JOIN projects p ON p.id = c.project_id
            WHERE r.id = ?
        """
        row = query_one(sql, (report_id,))
        if row:
            row["summary"] = json.loads(row.get("summary_json") or "{}")
        return row

    @staticmethod
    def create(
        comparison_id: int,
        report_title: str,
        report_format: str,
        file_name: str,
        file_path: str,
        summary: dict[str, Any],
    ) -> int:
        """Persist generated report metadata."""
        sql = """
            INSERT INTO reports (comparison_id, report_title, report_format, file_name, file_path, summary_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        return execute_query(
            sql,
            (
                comparison_id,
                report_title,
                report_format,
                file_name,
                file_path,
                json.dumps(summary),
                utc_now_iso(),
            ),
        )

    @staticmethod
    def log_history(
        action_type: str,
        title: str,
        project_id: Optional[int] = None,
        schema_id: Optional[int] = None,
        comparison_id: Optional[int] = None,
        risk_level: str = "INFO",
        risk_score: float = 0.0,
        details: Optional[dict[str, Any]] = None,
    ) -> int:
        """Append an entry to the analysis_history audit log."""
        sql = """
            INSERT INTO analysis_history (
                project_id, schema_id, comparison_id, action_type, title,
                risk_level, risk_score, details_json, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        return execute_query(
            sql,
            (
                project_id,
                schema_id,
                comparison_id,
                action_type,
                title,
                risk_level,
                float(risk_score),
                json.dumps(details or {}),
                utc_now_iso(),
            ),
        )

    @staticmethod
    def list_history(limit: int = 100) -> list[dict[str, Any]]:
        """Return recent analysis history entries."""
        sql = """
            SELECT h.*, p.name AS project_name
            FROM analysis_history h
            LEFT JOIN projects p ON p.id = h.project_id
            ORDER BY h.created_at DESC, h.id DESC
            LIMIT ?
        """
        rows = query_all(sql, (limit,))
        for row in rows:
            row["details"] = json.loads(row.get("details_json") or "{}")
        return rows
