"""Compares database indexes on shared tables."""
from __future__ import annotations

from typing import Any


def _idx_sig(idx: dict[str, Any]) -> tuple[Any, ...]:
    return (tuple(c.lower() for c in idx.get("columns", [])), bool(idx.get("is_unique", False)))


class IndexComparator:
    """Detects added and removed indexes between table versions."""

    def compare_table_indexes(self, table_name: str, base_table: dict[str, Any], target_table: dict[str, Any]) -> list[dict[str, Any]]:
        """Compare index signatures between base and target versions of a table."""
        base_map = {_idx_sig(i): i for i in base_table.get("indexes", [])}
        target_map = {_idx_sig(i): i for i in target_table.get("indexes", [])}
        changes: list[dict[str, Any]] = []

        for sig, old_idx in base_map.items():
            if sig not in target_map:
                changes.append(
                    {
                        "table_name": table_name,
                        "index_name": old_idx["name"],
                        "columns": old_idx.get("columns", []),
                        "is_unique": old_idx.get("is_unique", False),
                        "change_type": "REMOVED",
                        "severity": "MEDIUM",
                        "impact_summary": (
                            f"Removed index '{old_idx['name']}' on '{table_name}' ({', '.join(old_idx.get('columns', []))}); "
                            "queries filtering or joining on these columns may degrade."
                        ),
                    }
                )

        for sig, new_idx in target_map.items():
            if sig not in base_map:
                changes.append(
                    {
                        "table_name": table_name,
                        "index_name": new_idx["name"],
                        "columns": new_idx.get("columns", []),
                        "is_unique": new_idx.get("is_unique", False),
                        "change_type": "ADDED",
                        "severity": "MEDIUM" if new_idx.get("is_unique") else "LOW",
                        "impact_summary": (
                            f"Added {'UNIQUE ' if new_idx.get('is_unique') else ''}index '{new_idx['name']}' on '{table_name}'."
                        ),
                    }
                )

        return changes
