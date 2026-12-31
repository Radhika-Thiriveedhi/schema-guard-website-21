"""Application & query backward compatibility recommendations."""
from __future__ import annotations

from typing import Any


class CompatibilityRecommendations:
    """Suggests backward-compatible bridges for application queries and ORM layers."""

    def suggest(self, diff_result: dict[str, Any], compatibility: dict[str, Any]) -> list[dict[str, Any]]:
        """Provide compatibility mitigation advice."""
        recs: list[dict[str, Any]] = []

        for mc in diff_result.get("modified_columns", []):
            if mc.get("type_changed") and mc.get("type_status") not in ("WIDENING", "EQUIVALENT"):
                recs.append(
                    {
                        "category": "COMPATIBILITY",
                        "priority": "HIGH",
                        "table_name": mc["table_name"],
                        "title": f"Avoid in-place type swap on '{mc['table_name']}.{mc['column_name']}'",
                        "recommendation": (
                            f"Changing '{mc['column_name']}' from {mc['old_type']} to {mc['new_type']} can break "
                            "existing joins and application parsers. Introduce a shadow column (e.g., "
                            f"'{mc['column_name']}_v2'), dual-write during transition, and cut over consumers cleanly."
                        ),
                        "pattern": "Shadow Column & Dual-Write",
                    }
                )

        if not compatibility.get("backward_compatible", True) and not recs:
            recs.append(
                {
                    "category": "COMPATIBILITY",
                    "priority": "HIGH",
                    "table_name": "*",
                    "title": "Coordinate schema deployment with maintenance window or compatibility view",
                    "recommendation": (
                        "Backward-incompatible changes detected. Provide temporary compatibility views or deploy "
                        "application code tolerant of both schema versions before running DDL."
                    ),
                    "pattern": "Compatibility View / Phased Deploy",
                }
            )

        return recs
