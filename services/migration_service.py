"""Service for generating, validating, saving, and previewing SQL migrations."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from config import Config
from migration.migration_preview import MigrationPreview
from migration.migration_reporter import MigrationReporter
from models.comparison_model import ComparisonModel
from models.migration_model import MigrationModel
from models.report_model import ReportModel
from models.risk_model import RiskModel
from models.schema_model import SchemaModel
from utils.date_utils import timestamp_slug
from utils.file_handler import save_text_artifact


class MigrationService:
    """Handles migration script previews, rollback analysis, and file persistence."""

    def __init__(self) -> None:
        self.preview_builder = MigrationPreview()
        self.reporter = MigrationReporter()

    def build_live_preview(self, comparison_id: int, dialect: Optional[str] = None) -> dict[str, Any]:
        """Compute migration & rollback preview for a comparison without forcing disk write."""
        comp = ComparisonModel.get_by_id(comparison_id)
        if not comp:
            raise ValueError("Comparison not found.")
        base = SchemaModel.get_by_id(comp["base_schema_id"])
        target = SchemaModel.get_by_id(comp["target_schema_id"])
        if not base or not target:
            raise ValueError("Base or target schema missing.")
        eff_dialect = dialect or comp.get("dialect") or "postgres"
        return self.preview_builder.build_preview(
            base["normalized"],
            target["normalized"],
            comp["diff_summary"],
            dialect=eff_dialect,
        )

    def generate_and_save(
        self,
        comparison_id: int,
        dialect: Optional[str] = None,
        output_dir: Path | None = None,
    ) -> dict[str, Any]:
        """Generate forward and rollback scripts, validate syntax, and persist artifacts."""
        comp = ComparisonModel.get_by_id(comparison_id)
        if not comp:
            raise ValueError("Comparison not found.")
        preview = self.build_live_preview(comparison_id, dialect=dialect)
        eff_dialect = preview["dialect"]
        target_dir = Path(output_dir or Config.GENERATED_MIGRATIONS_FOLDER)
        stamp = timestamp_slug()

        fwd_name = f"migration_cmp{comparison_id}_{eff_dialect}_{stamp}.sql"
        rb_name = f"rollback_cmp{comparison_id}_{eff_dialect}_{stamp}.sql"
        fwd_path = save_text_artifact(preview["forward_sql"], fwd_name, target_dir)
        rb_path = save_text_artifact(preview["rollback_sql"], rb_name, target_dir)

        script_id = MigrationModel.create(
            comparison_id=comparison_id,
            dialect=eff_dialect,
            forward_sql=preview["forward_sql"],
            rollback_sql=preview["rollback_sql"],
            is_valid_syntax=preview["validation"]["is_valid"],
            validation_notes=preview["validation"]["notes"],
            rollback_feasibility=preview["rollback_analysis"]["feasibility"],
            rollback_notes=preview["rollback_analysis"]["notes"],
            file_path=str(fwd_path),
            rollback_file_path=str(rb_path),
        )

        ReportModel.log_history(
            action_type="MIGRATION_GENERATED",
            title=f"Generated {eff_dialect.upper()} migration preview for '{comp['comparison_title']}'",
            project_id=comp["project_id"],
            comparison_id=comparison_id,
            risk_level=comp["risk_level"],
            risk_score=comp["overall_risk_score"],
            details={"script_id": script_id, "file": fwd_name},
        )
        return {
            "script_id": script_id,
            "preview": preview,
            "file_path": str(fwd_path),
            "rollback_file_path": str(rb_path),
        }

    def get_latest_or_preview(self, comparison_id: int, dialect: Optional[str] = None) -> dict[str, Any]:
        """Return saved script record along with live preview metadata."""
        comp = ComparisonModel.get_by_id(comparison_id)
        if not comp:
            raise ValueError("Comparison not found.")
        preview = self.build_live_preview(comparison_id, dialect=dialect)
        saved = MigrationModel.get_latest_by_comparison(comparison_id)
        risk = RiskModel.get_by_comparison(comparison_id) or {}
        runbook = self.reporter.render_markdown_runbook(comp, preview, risk)
        return {
            "comparison": comp,
            "preview": preview,
            "saved_script": saved,
            "risk": risk,
            "runbook_markdown": runbook,
        }
