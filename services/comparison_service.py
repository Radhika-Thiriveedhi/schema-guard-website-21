"""Service orchestrating schema comparisons, risk evaluation, and What-If simulation."""
from __future__ import annotations

from typing import Any, Optional

from comparator.comparison_engine import ComparisonEngine
from migration.migration_preview import MigrationPreview
from models.comparison_model import ComparisonModel
from models.project_model import ProjectModel
from models.report_model import ReportModel
from models.risk_model import RiskModel
from models.schema_model import SchemaModel
from parser.parser_factory import ParserFactory
from risk_engine.risk_recommendation_engine import RiskRecommendationEngine


class ComparisonService:
    """Executes persistent comparisons and non-destructive What-If simulations."""

    def __init__(self) -> None:
        self.comparison_engine = ComparisonEngine()
        self.risk_engine = RiskRecommendationEngine()
        self.parser_factory = ParserFactory()
        self.migration_preview = MigrationPreview()

    def compare_saved_schemas(
        self,
        base_schema_id: int,
        target_schema_id: int,
        comparison_title: str = "",
        dialect: Optional[str] = None,
    ) -> int:
        """Compare two persisted schema snapshots, score risks, and store findings."""
        if base_schema_id == target_schema_id:
            raise ValueError("Please choose two different schema versions to compare.")

        base = SchemaModel.get_by_id(base_schema_id)
        target = SchemaModel.get_by_id(target_schema_id)
        if not base or not target:
            raise ValueError("One or both selected schema versions were not found.")

        effective_dialect = dialect or target.get("dialect") or base.get("dialect") or "postgres"
        base_norm = base["normalized"]
        target_norm = target["normalized"]

        diff_result = self.comparison_engine.run_comparison(base_norm, target_norm)
        risk_result = self.risk_engine.evaluate(base_norm, target_norm, diff_result, dialect=effective_dialect)

        title = (comparison_title or "").strip() or (
            f"{base['project_name']}: {base['version_label']} → {target['version_label']}"
        )

        comparison_id = ComparisonModel.create(
            project_id=target["project_id"],
            base_schema_id=base_schema_id,
            target_schema_id=target_schema_id,
            comparison_title=title,
            dialect=effective_dialect,
            diff_result=diff_result,
            risk_result=risk_result,
        )
        RiskModel.upsert(comparison_id, risk_result)
        ProjectModel.touch(target["project_id"])

        ReportModel.log_history(
            action_type="COMPARISON_RUN",
            title=title,
            project_id=target["project_id"],
            schema_id=target_schema_id,
            comparison_id=comparison_id,
            risk_level=risk_result["risk_level"],
            risk_score=risk_result["risk_score"],
            details={"total_changes": diff_result["counts"]["total_changes"]},
        )
        return comparison_id

    def simulate_what_if(
        self,
        base_schema_id: int,
        proposed_content: str,
        proposed_format: str = "sql",
        dialect: str = "postgres",
    ) -> dict[str, Any]:
        """Run an in-memory What-If migration analysis without modifying database state."""
        base = SchemaModel.get_by_id(base_schema_id)
        if not base:
            raise ValueError("Base schema snapshot not found.")

        base_norm = base["normalized"]
        target_norm = self.parser_factory.parse_and_normalize(
            proposed_content,
            source_format=proposed_format,
            dialect=dialect,
            schema_name=f"what_if_target_{base['version_label']}",
        )
        diff_result = self.comparison_engine.run_comparison(base_norm, target_norm)
        risk_result = self.risk_engine.evaluate(base_norm, target_norm, diff_result, dialect=dialect)
        preview = self.migration_preview.build_preview(base_norm, target_norm, diff_result, dialect=dialect)

        return {
            "base_schema": base,
            "diff": diff_result,
            "risk": risk_result,
            "preview": preview,
        }

    def list_comparisons(self, project_id: Optional[int] = None) -> list[dict[str, Any]]:
        """List saved comparisons."""
        return ComparisonModel.list_all(project_id=project_id)

    def get_comparison_bundle(self, comparison_id: int) -> Optional[dict[str, Any]]:
        """Return comparison record, granular changes, risk result, and base/target metadata."""
        comparison = ComparisonModel.get_by_id(comparison_id)
        if not comparison:
            return None
        changes = ComparisonModel.list_changes(comparison_id)
        risk = RiskModel.get_by_comparison(comparison_id)
        base_schema = SchemaModel.get_by_id(comparison["base_schema_id"])
        target_schema = SchemaModel.get_by_id(comparison["target_schema_id"])
        return {
            "comparison": comparison,
            "diff": comparison["diff_summary"],
            "changes": changes,
            "risk": risk,
            "base_schema": base_schema,
            "target_schema": target_schema,
        }
