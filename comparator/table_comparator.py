"""Compares a shared table across columns, constraints, and indexes."""
from __future__ import annotations

from typing import Any

from comparator.column_comparator import ColumnComparator
from comparator.constraint_comparator import ConstraintComparator
from comparator.index_comparator import IndexComparator


class TableComparator:
    """Performs complete structural diffing for a table present in both schemas."""

    def __init__(self) -> None:
        self.column_comparator = ColumnComparator()
        self.constraint_comparator = ConstraintComparator()
        self.index_comparator = IndexComparator()

    def compare_table(self, table_name: str, base_table: dict[str, Any], target_table: dict[str, Any]) -> dict[str, Any]:
        """Diff columns, constraints, and indexes for a single shared table."""
        col_diff = self.column_comparator.compare_table_columns(table_name, base_table, target_table)
        constraint_changes = self.constraint_comparator.compare_table_constraints(table_name, base_table, target_table)
        index_changes = self.index_comparator.compare_table_indexes(table_name, base_table, target_table)

        has_changes = bool(
            col_diff["added_columns"]
            or col_diff["deleted_columns"]
            or col_diff["modified_columns"]
            or constraint_changes
            or index_changes
        )
        return {
            "table_name": table_name,
            "has_changes": has_changes,
            "added_columns": col_diff["added_columns"],
            "deleted_columns": col_diff["deleted_columns"],
            "modified_columns": col_diff["modified_columns"],
            "constraint_changes": constraint_changes,
            "index_changes": index_changes,
        }
