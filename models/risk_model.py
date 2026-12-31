"""Database persistence model for risk evaluation results."""
from __future__ import annotations

import json
from typing import Any, Optional

from database.db import execute_query, query_one
from utils.date_utils import utc_now_iso


class RiskModel:
    """Data access operations for the risk_results table."""

    @staticmethod
    def get_by_comparison(comparison_id: int) -> Optional[dict[str, Any]]:
        """Fetch hydrated risk assessment results for a comparison."""
        row = query_one("SELECT * FROM risk_results WHERE comparison_id = ?", (comparison_id,))
        if row:
            row["breaking_changes"] = json.loads(row.get("breaking_changes_json") or "[]")
            row["data_loss_risks"] = json.loads(row.get("data_loss_risks_json") or "[]")
            row["compatibility"] = json.loads(row.get("compatibility_json") or "{}")
            row["dependency_impacts"] = json.loads(row.get("dependency_impacts_json") or "[]")
            row["checklist"] = json.loads(row.get("checklist_json") or "[]")
            row["recommendations"] = json.loads(row.get("recommendations_json") or "[]")
        return row

    @staticmethod
    def upsert(comparison_id: int, risk_result: dict[str, Any]) -> int:
        """Store or replace the risk evaluation for a comparison."""
        execute_query("DELETE FROM risk_results WHERE comparison_id = ?", (comparison_id,))
        breaking = risk_result.get("breaking_changes", [])
        data_loss = risk_result.get("data_loss_risks", [])
        compat = risk_result.get("compatibility", {})
        dep_impacts = risk_result.get("dependency_impacts", [])
        checklist = risk_result.get("checklist", [])
        recs = risk_result.get("recommendations", [])
        compat_issues_count = len(compat.get("issues", []))

        sql = """
            INSERT INTO risk_results (
                comparison_id, risk_score, risk_level, breaking_changes_count,
                data_loss_risks_count, compatibility_issues_count, dependency_impacts_count,
                breaking_changes_json, data_loss_risks_json, compatibility_json,
                dependency_impacts_json, checklist_json, recommendations_json, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        return execute_query(
            sql,
            (
                comparison_id,
                float(risk_result.get("risk_score", 0.0)),
                risk_result.get("risk_level", "LOW"),
                len(breaking),
                len(data_loss),
                compat_issues_count,
                len(dep_impacts),
                json.dumps(breaking),
                json.dumps(data_loss),
                json.dumps(compat),
                json.dumps(dep_impacts),
                json.dumps(checklist),
                json.dumps(recs),
                utc_now_iso(),
            ),
        )
