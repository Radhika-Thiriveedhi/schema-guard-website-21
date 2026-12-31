"""Bundles forward migration SQL, rollback SQL, execution plan, and validation diagnostics."""
from __future__ import annotations

from typing import Any

from migration.migration_analyzer import MigrationAnalyzer
from migration.migration_generator import MigrationGenerator
from migration.migration_validator import GeneratedMigrationValidator
from migration.rollback_generator import RollbackGenerator


class MigrationPreview:
    """Builds complete preview payloads without applying anything to any live database."""

    def __init__(self) -> None:
        self.analyzer = MigrationAnalyzer()
        self.generator = MigrationGenerator()
        self.rollback_generator = RollbackGenerator()
        self.validator = GeneratedMigrationValidator()

    def build_preview(
        self,
        base_schema: dict[str, Any],
        target_schema: dict[str, Any],
        diff_result: dict[str, Any],
        dialect: str = "postgres",
    ) -> dict[str, Any]:
        """Generate forward + rollback SQL scripts, execution steps, and syntax validation."""
        plan = self.analyzer.build_execution_plan(base_schema, target_schema, diff_result)
        forward_sql = self.generator.generate(base_schema, target_schema, diff_result, dialect=dialect)
        rollback_pkg = self.rollback_generator.generate(base_schema, target_schema, diff_result, dialect=dialect)
        validation = self.validator.validate(forward_sql, dialect=dialect)

        return {
            "dialect": dialect,
            "plan": plan,
            "forward_sql": forward_sql,
            "rollback_sql": rollback_pkg["rollback_sql"],
            "rollback_analysis": rollback_pkg["analysis"],
            "validation": validation,
        }
