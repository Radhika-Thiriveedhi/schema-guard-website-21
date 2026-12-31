"""Deterministic weighted migration risk scoring engine."""
from __future__ import annotations

from typing import Any

from utils.constants import RISK_WEIGHTS


class RiskScorer:
    """Computes a bounded 0-100 risk score and category breakdown."""

    def score(
        self,
        diff_result: dict[str, Any],
        breaking_changes: list[dict[str, Any]],
        data_loss_risks: list[dict[str, Any]],
        dependency_impacts: list[dict[str, Any]],
        compatibility: dict[str, Any],
    ) -> dict[str, Any]:
        """Score schema changes across structural, data-loss, compatibility, and dependency dimensions."""
        raw_points = 0.0
        breakdown = {
            "destructive_schema_points": 0.0,
            "data_conversion_points": 0.0,
            "constraint_integrity_points": 0.0,
            "compatibility_points": 0.0,
        }

        for _ in diff_result.get("deleted_tables", []):
            pts = RISK_WEIGHTS["DELETED_TABLE"]
            raw_points += pts
            breakdown["destructive_schema_points"] += pts

        for _ in diff_result.get("deleted_columns", []):
            pts = RISK_WEIGHTS["DELETED_COLUMN"]
            raw_points += pts
            breakdown["destructive_schema_points"] += pts

        for ac in diff_result.get("added_columns", []):
            pts = RISK_WEIGHTS["ADDED_NOT_NULL_NO_DEFAULT"] if ac.get("unsafe_not_null") else RISK_WEIGHTS["ADDED_NULLABLE_COLUMN"]
            raw_points += pts
            breakdown["compatibility_points"] += pts

        for mc in diff_result.get("modified_columns", []):
            status = mc.get("type_status", "IDENTICAL")
            if status == "NARROWING":
                pts = RISK_WEIGHTS["DATA_TYPE_NARROWING"]
                breakdown["data_conversion_points"] += pts
            elif status in ("INCOMPATIBLE", "COERCIBLE_TYPE_CHANGE"):
                pts = RISK_WEIGHTS["DATA_TYPE_INCOMPATIBLE"]
                breakdown["data_conversion_points"] += pts
            elif status == "WIDENING":
                pts = RISK_WEIGHTS["DATA_TYPE_WIDENING"]
                breakdown["data_conversion_points"] += pts
            else:
                pts = 0
            raw_points += pts

            if mc.get("became_not_null"):
                npts = RISK_WEIGHTS["NULLABLE_TO_NOT_NULL"]
                raw_points += npts
                breakdown["compatibility_points"] += npts
            elif mc.get("became_nullable"):
                npts = RISK_WEIGHTS["NOT_NULL_TO_NULLABLE"]
                raw_points += npts
                breakdown["compatibility_points"] += npts

            if mc.get("pk_changed"):
                ppts = RISK_WEIGHTS["MODIFIED_PRIMARY_KEY"]
                raw_points += ppts
                breakdown["constraint_integrity_points"] += ppts

        for con in diff_result.get("constraint_changes", []):
            ctype = con.get("constraint_type")
            action = con.get("change_type")
            if ctype == "FOREIGN KEY" and action == "REMOVED":
                pts = RISK_WEIGHTS["REMOVED_FOREIGN_KEY"]
            elif ctype == "PRIMARY KEY" and action == "REMOVED":
                pts = RISK_WEIGHTS["REMOVED_PRIMARY_KEY"]
            elif ctype == "UNIQUE" and action == "ADDED":
                pts = RISK_WEIGHTS["ADDED_UNIQUE_CONSTRAINT"]
            elif ctype == "CHECK" and action == "ADDED":
                pts = RISK_WEIGHTS["ADDED_CHECK_CONSTRAINT"]
            elif ctype == "FOREIGN KEY" and action == "ADDED":
                pts = RISK_WEIGHTS["ADDED_FOREIGN_KEY"]
            else:
                pts = 5
            raw_points += pts
            breakdown["constraint_integrity_points"] += pts

        for dep in dependency_impacts:
            if dep.get("impact_type") == "ORPHANED_REFERENCE":
                pts = RISK_WEIGHTS["ORPHANED_REFERENCE"]
                raw_points += pts
                breakdown["constraint_integrity_points"] += pts

        for _ in diff_result.get("added_tables", []):
            raw_points += RISK_WEIGHTS["ADDED_TABLE"]

        total_score = round(min(100.0, raw_points), 1)
        return {
            "score": total_score,
            "raw_points": round(raw_points, 1),
            "breakdown": breakdown,
            "counts": {
                "breaking": len(breaking_changes),
                "data_loss": len(data_loss_risks),
                "compatibility": len(compatibility.get("issues", [])),
                "dependencies": len(dependency_impacts),
            },
        }
