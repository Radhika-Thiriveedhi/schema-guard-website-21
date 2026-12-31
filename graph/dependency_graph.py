"""Builds dependency hierarchy and blast-radius graph views."""
from __future__ import annotations

from typing import Any

from analyzer.dependency_analyzer import DependencyAnalyzer


class DependencyGraph:
    """Computes layered dependency structures and table blast radius details."""

    def __init__(self) -> None:
        self.dependency_analyzer = DependencyAnalyzer()

    def build(self, normalized_schema: dict[str, Any]) -> dict[str, Any]:
        """Return topological layers, cycle warnings, and per-table blast radius."""
        analysis = self.dependency_analyzer.analyze(normalized_schema)
        metrics = analysis.get("table_metrics", [])
        layers: dict[int, list[str]] = {}
        depths: dict[str, int] = {}

        # Compute depth from creation order
        parents_lookup = {m["table_name"]: m["depends_on"] for m in metrics}
        for tbl in analysis.get("creation_order", []):
            parent_depths = [depths.get(p, 0) for p in parents_lookup.get(tbl, [])]
            depth = (max(parent_depths) + 1) if parent_depths else 0
            depths[tbl] = depth
            layers.setdefault(depth, []).append(tbl)

        return {
            "creation_order": analysis.get("creation_order", []),
            "drop_order": analysis.get("drop_order", []),
            "has_cycles": analysis.get("has_cycles", False),
            "cyclic_tables": analysis.get("cyclic_tables", []),
            "layers": [{"depth": d, "tables": tbls} for d, tbls in sorted(layers.items())],
            "table_metrics": metrics,
        }
