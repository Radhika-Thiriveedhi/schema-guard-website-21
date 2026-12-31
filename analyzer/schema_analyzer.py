"""Top-level schema structural inspection orchestrator."""
from __future__ import annotations

from typing import Any

from analyzer.column_analyzer import ColumnAnalyzer
from analyzer.constraint_analyzer import ConstraintAnalyzer
from analyzer.dependency_analyzer import DependencyAnalyzer
from analyzer.foreign_key_analyzer import ForeignKeyAnalyzer
from analyzer.index_analyzer import IndexAnalyzer
from analyzer.primary_key_analyzer import PrimaryKeyAnalyzer
from analyzer.relationship_analyzer import RelationshipAnalyzer
from analyzer.table_analyzer import TableAnalyzer


class SchemaAnalyzer:
    """Combines table, column, constraint, relationship, and dependency analyzers."""

    def __init__(self) -> None:
        self.table_analyzer = TableAnalyzer()
        self.column_analyzer = ColumnAnalyzer()
        self.pk_analyzer = PrimaryKeyAnalyzer()
        self.fk_analyzer = ForeignKeyAnalyzer()
        self.index_analyzer = IndexAnalyzer()
        self.constraint_analyzer = ConstraintAnalyzer()
        self.relationship_analyzer = RelationshipAnalyzer()
        self.dependency_analyzer = DependencyAnalyzer()

    def analyze(self, normalized_schema: dict[str, Any]) -> dict[str, Any]:
        """Run full structural analysis on a normalized schema."""
        return {
            "tables": self.table_analyzer.analyze_tables(normalized_schema),
            "columns": self.column_analyzer.analyze_schema_columns(normalized_schema),
            "primary_keys": self.pk_analyzer.analyze(normalized_schema),
            "foreign_keys": self.fk_analyzer.analyze(normalized_schema),
            "indexes": self.index_analyzer.analyze(normalized_schema),
            "constraints": self.constraint_analyzer.analyze(normalized_schema),
            "relationships": self.relationship_analyzer.analyze(normalized_schema),
            "dependencies": self.dependency_analyzer.analyze(normalized_schema),
        }
