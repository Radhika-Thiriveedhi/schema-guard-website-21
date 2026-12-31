"""Constraint inventory and summary analyzer."""
from __future__ import annotations

from collections import Counter
from typing import Any


class ConstraintAnalyzer:
    """Identifies primary keys, foreign keys, unique, and check constraints."""

    def analyze(self, normalized_schema: dict[str, Any]) -> dict[str, Any]:
        """Summarize constraints grouped by type and table."""
        type_counts: Counter[str] = Counter()
        all_constraints: list[dict[str, Any]] = []

        for tbl_name, tbl in normalized_schema.get("tables", {}).items():
            for c in tbl.get("constraints", []):
                ctype = c.get("type", "CHECK")
                type_counts[ctype] += 1
                all_constraints.append(dict(c, table_name=tbl_name))

        return {
            "total_constraints": len(all_constraints),
            "by_type": dict(type_counts),
            "constraints": all_constraints,
        }
