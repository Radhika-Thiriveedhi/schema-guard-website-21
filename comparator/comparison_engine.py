"""High-level ComparisonEngine combining SchemaComparator and Pandas tabular summaries."""
from __future__ import annotations

from typing import Any

import pandas as pd

from comparator.schema_comparator import SchemaComparator


class ComparisonEngine:
    """Runs schema diffs and prepares Pandas-backed comparison tables for UI & exports."""

    def __init__(self) -> None:
        self.comparator = SchemaComparator()

    def run_comparison(self, base_schema: dict[str, Any], target_schema: dict[str, Any]) -> dict[str, Any]:
        """Compare base and target normalized schemas and enrich with tabular summary."""
        diff_result = self.comparator.compare(base_schema, target_schema)
        diff_result["table_matrix"] = self.build_table_summary_matrix(diff_result)
        return diff_result

    def build_changes_dataframe(self, diff_result: dict[str, Any]) -> pd.DataFrame:
        """Convert granular change items into a Pandas DataFrame for sorting/exporting."""
        items = diff_result.get("change_items", [])
        if not items:
            return pd.DataFrame(
                columns=[
                    "category",
                    "change_type",
                    "table_name",
                    "element_name",
                    "before_value",
                    "after_value",
                    "severity",
                    "is_breaking",
                    "is_data_loss",
                    "impact_summary",
                ]
            )
        rows = [
            {
                "category": it["category"],
                "change_type": it["change_type"],
                "table_name": it["table_name"],
                "element_name": it["element_name"],
                "before_value": it["before_value"],
                "after_value": it["after_value"],
                "severity": it["severity"],
                "is_breaking": bool(it["is_breaking"]),
                "is_data_loss": bool(it["is_data_loss"]),
                "impact_summary": it["impact_summary"],
            }
            for it in items
        ]
        return pd.DataFrame(rows)

    def build_table_summary_matrix(self, diff_result: dict[str, Any]) -> list[dict[str, Any]]:
        """Group changes by table using Pandas to produce a per-table change count matrix."""
        df = self.build_changes_dataframe(diff_result)
        if df.empty:
            return []
        grouped = (
            df.groupby("table_name", as_index=False)
            .agg(
                total_changes=("change_type", "count"),
                breaking_count=("is_breaking", "sum"),
                data_loss_count=("is_data_loss", "sum"),
                highest_severity=("severity", self._max_severity),
            )
            .sort_values(by=["breaking_count", "total_changes", "table_name"], ascending=[False, False, True])
        )
        return grouped.to_dict(orient="records")

    @staticmethod
    def _max_severity(series: pd.Series) -> str:
        order = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1}
        reverse = {4: "CRITICAL", 3: "HIGH", 2: "MEDIUM", 1: "LOW"}
        max_rank = max((order.get(str(v).upper(), 1) for v in series), default=1)
        return reverse[max_rank]
