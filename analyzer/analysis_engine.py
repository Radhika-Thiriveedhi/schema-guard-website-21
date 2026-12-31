"""Unified AnalysisEngine facade for single-schema inspection and hygiene reporting."""
from __future__ import annotations

from typing import Any

from analyzer.migration_risk_analyzer import MigrationRiskAnalyzer
from analyzer.schema_analyzer import SchemaAnalyzer


class AnalysisEngine:
    """High-level entry point for inspecting normalized database schemas."""

    def __init__(self) -> None:
        self.schema_analyzer = SchemaAnalyzer()
        self.risk_analyzer = MigrationRiskAnalyzer()

    def analyze_schema(self, normalized_schema: dict[str, Any]) -> dict[str, Any]:
        """Produce structural analysis plus baseline hygiene warnings."""
        structural = self.schema_analyzer.analyze(normalized_schema)
        hygiene_warnings = self.risk_analyzer.evaluate_baseline_hygiene(structural)
        structural["hygiene_warnings"] = hygiene_warnings
        return structural
