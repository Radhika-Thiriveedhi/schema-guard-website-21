"""Compares column data types using DataTypeAnalyzer transition rules."""
from __future__ import annotations

from typing import Any

from analyzer.data_type_analyzer import DataTypeAnalyzer


class DataTypeComparator:
    """Evaluates type modifications between base and target column definitions."""

    def __init__(self) -> None:
        self.analyzer = DataTypeAnalyzer()

    def compare(self, old_col: dict[str, Any], new_col: dict[str, Any]) -> dict[str, Any]:
        """Return detailed transition classification for two versions of the same column."""
        transition = self.analyzer.classify_type_transition(old_col, new_col)
        changed = transition["status"] != "IDENTICAL"
        return {
            "changed": changed,
            "old_type": old_col.get("raw_type", ""),
            "new_type": new_col.get("raw_type", ""),
            "old_base_type": old_col.get("base_type", ""),
            "new_base_type": new_col.get("base_type", ""),
            "status": transition["status"],
            "is_breaking": transition["is_breaking"],
            "is_data_loss": transition["is_data_loss"],
            "reason": transition["reason"],
        }
