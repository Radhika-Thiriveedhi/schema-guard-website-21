"""Migration safety checklist builder and pre-flight validator."""
from __future__ import annotations

from typing import Any


class MigrationValidator:
    """Produces a structured Migration Safety Checklist tailored to the detected diff."""

    def build_safety_checklist(
        self,
        diff_result: dict[str, Any],
        data_loss_risks: list[dict[str, Any]],
        dependency_impacts: list[dict[str, Any]],
        compatibility: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Evaluate 5 core migration safety gates."""
        has_data_loss = len(data_loss_risks) > 0
        has_constraint_changes = len(diff_result.get("constraint_changes", [])) > 0
        has_dep_impacts = len(dependency_impacts) > 0
        has_type_changes = any(mc.get("type_changed") for mc in diff_result.get("modified_columns", []))
        is_compatible = compatibility.get("backward_compatible", True)

        return [
            {
                "id": "backup_snapshot",
                "title": "Backup & Point-in-Time Snapshot",
                "status": "REQUIRED" if has_data_loss else "RECOMMENDED",
                "checked_default": False,
                "detail": (
                    "Mandatory full snapshot / table export before running destructive column or table drops."
                    if has_data_loss
                    else "Verify automated database snapshot is fresh before executing DDL."
                ),
            },
            {
                "id": "data_conversion",
                "title": "Data Conversion & Backfill Verification",
                "status": "ACTION_NEEDED" if has_type_changes or any(a.get("unsafe_not_null") for a in diff_result.get("added_columns", [])) else "PASS",
                "checked_default": not (has_type_changes or any(a.get("unsafe_not_null") for a in diff_result.get("added_columns", []))),
                "detail": (
                    "Test type casts and NULL-to-DEFAULT backfills on staging copy with production-like values."
                    if has_type_changes
                    else "No risky data type conversions detected."
                ),
            },
            {
                "id": "constraint_integrity",
                "title": "Constraint & Referential Integrity Audit",
                "status": "REVIEW" if has_constraint_changes else "PASS",
                "checked_default": not has_constraint_changes,
                "detail": (
                    "Validate existing rows against added UNIQUE/CHECK/FK rules and review removed FKs."
                    if has_constraint_changes
                    else "No constraint modifications detected."
                ),
            },
            {
                "id": "dependency_review",
                "title": "Downstream Table & Consumer Review",
                "status": "REVIEW" if has_dep_impacts else "PASS",
                "checked_default": not has_dep_impacts,
                "detail": (
                    f"{len(dependency_impacts)} downstream dependency or FK impact(s) require owner sign-off."
                    if has_dep_impacts
                    else "No cross-table dependency breakages identified."
                ),
            },
            {
                "id": "rolling_compatibility",
                "title": "Zero-Downtime / Rolling Deploy Compatibility",
                "status": "BLOCKER" if not is_compatible else "PASS",
                "checked_default": is_compatible,
                "detail": compatibility.get("summary", ""),
            },
        ]
