"""Detects attribute-level changes on columns present in both schema versions."""
from __future__ import annotations

from typing import Any

from comparator.data_type_comparator import DataTypeComparator


class ModifiedColumnDetector:
    """Identifies changes in data type, nullability, default values, PK, or uniqueness."""

    def __init__(self) -> None:
        self.type_comparator = DataTypeComparator()

    def detect(self, table_name: str, base_cols: dict[str, Any], target_cols: dict[str, Any]) -> list[dict[str, Any]]:
        """Return detailed modification records for shared columns whose attributes differ."""
        modified: list[dict[str, Any]] = []
        for col_key, old_col in base_cols.items():
            if col_key not in target_cols:
                continue
            new_col = target_cols[col_key]
            type_diff = self.type_comparator.compare(old_col, new_col)
            nullability_changed = bool(old_col.get("nullable", True)) != bool(new_col.get("nullable", True))
            became_not_null = bool(old_col.get("nullable", True)) and not bool(new_col.get("nullable", True))
            became_nullable = not bool(old_col.get("nullable", True)) and bool(new_col.get("nullable", True))
            default_changed = (old_col.get("default_value") or None) != (new_col.get("default_value") or None)
            pk_changed = bool(old_col.get("is_primary_key", False)) != bool(new_col.get("is_primary_key", False))
            unique_changed = bool(old_col.get("is_unique", False)) != bool(new_col.get("is_unique", False))

            if not any([type_diff["changed"], nullability_changed, default_changed, pk_changed, unique_changed]):
                continue

            reasons: list[str] = []
            is_breaking = bool(type_diff["is_breaking"])
            is_data_loss = bool(type_diff["is_data_loss"])
            severity = "LOW"

            if type_diff["changed"]:
                reasons.append(type_diff["reason"])
                if type_diff["status"] in ("INCOMPATIBLE", "NARROWING"):
                    severity = "HIGH"
                elif type_diff["status"] == "COERCIBLE_TYPE_CHANGE":
                    severity = "HIGH"
                else:
                    severity = "LOW"

            if became_not_null:
                is_breaking = True
                if severity == "LOW":
                    severity = "HIGH"
                reasons.append("Nullability tightened from NULLABLE to NOT NULL; existing NULL rows will cause migration failure.")
            elif became_nullable:
                if severity == "LOW":
                    severity = "MEDIUM"
                reasons.append("Nullability relaxed from NOT NULL to NULLABLE; application code expecting non-null values may need null checks.")

            if pk_changed:
                is_breaking = True
                severity = "CRITICAL"
                reasons.append("Primary key membership changed on this column.")

            if unique_changed:
                if not old_col.get("is_unique") and new_col.get("is_unique"):
                    is_breaking = True
                    if severity == "LOW":
                        severity = "MEDIUM"
                    reasons.append("Added UNIQUE requirement; duplicate existing values will fail migration.")
                else:
                    reasons.append("Removed UNIQUE constraint from column.")

            if default_changed:
                reasons.append(
                    f"DEFAULT changed from {old_col.get('default_value') or 'NONE'} to {new_col.get('default_value') or 'NONE'}."
                )

            modified.append(
                {
                    "table_name": table_name,
                    "column_name": new_col["name"],
                    "old_col": old_col,
                    "new_col": new_col,
                    "type_changed": type_diff["changed"],
                    "type_status": type_diff["status"],
                    "old_type": type_diff["old_type"],
                    "new_type": type_diff["new_type"],
                    "nullability_changed": nullability_changed,
                    "became_not_null": became_not_null,
                    "became_nullable": became_nullable,
                    "default_changed": default_changed,
                    "old_default": old_col.get("default_value"),
                    "new_default": new_col.get("default_value"),
                    "pk_changed": pk_changed,
                    "unique_changed": unique_changed,
                    "severity": severity,
                    "is_breaking": is_breaking,
                    "is_data_loss": is_data_loss,
                    "impact_summary": " ".join(reasons),
                }
            )
        return modified
