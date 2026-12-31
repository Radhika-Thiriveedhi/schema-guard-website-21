"""Column comparison coordinator combining added, deleted, and modified column detectors."""
from __future__ import annotations

from typing import Any

from comparator.added_column_detector import AddedColumnDetector
from comparator.deleted_column_detector import DeletedColumnDetector
from comparator.modified_column_detector import ModifiedColumnDetector


class ColumnComparator:
    """Compares columns between two versions of the same table."""

    def __init__(self) -> None:
        self.added_detector = AddedColumnDetector()
        self.deleted_detector = DeletedColumnDetector()
        self.modified_detector = ModifiedColumnDetector()

    def compare_table_columns(self, table_name: str, base_table: dict[str, Any], target_table: dict[str, Any]) -> dict[str, Any]:
        """Return added, deleted, and modified column lists for a shared table."""
        base_cols = {c["name"].lower(): c for c in base_table.get("columns", [])}
        target_cols = {c["name"].lower(): c for c in target_table.get("columns", [])}
        return {
            "added_columns": self.added_detector.detect(table_name, base_cols, target_cols),
            "deleted_columns": self.deleted_detector.detect(table_name, base_cols, target_cols),
            "modified_columns": self.modified_detector.detect(table_name, base_cols, target_cols),
        }
