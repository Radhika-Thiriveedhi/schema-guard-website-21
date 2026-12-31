"""Business logic service for projects and demo workspace seeding."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from config import Config
from models.project_model import ProjectModel
from models.report_model import ReportModel
from models.schema_model import SchemaModel
from utils.validators import validate_project_payload


class ProjectService:
    """Handles project creation, lookup, version timeline aggregation, and deletion."""

    @staticmethod
    def list_projects() -> list[dict[str, Any]]:
        """Return all projects enriched with summary metrics."""
        return ProjectModel.list_all()

    @staticmethod
    def get_project(project_id: int) -> Optional[dict[str, Any]]:
        """Return project metadata by ID."""
        return ProjectModel.get_by_id(project_id)

    @staticmethod
    def create_project(
        name: str,
        description: str = "",
        default_dialect: str = "postgres",
        environment: str = "production",
        owner_team: str = "Platform Data Engineering",
    ) -> int:
        """Validate inputs and create a new SchemaGuard project."""
        valid_name, valid_dialect = validate_project_payload(name, default_dialect)
        if ProjectModel.get_by_slug(valid_name.lower().replace(" ", "-")) and any(
            p["name"].lower() == valid_name.lower() for p in ProjectModel.list_all()
        ):
            raise ValueError(f"A project named '{valid_name}' already exists.")
        project_id = ProjectModel.create(
            name=valid_name,
            description=description,
            default_dialect=valid_dialect,
            environment=environment,
            owner_team=owner_team,
        )
        ReportModel.log_history(
            action_type="PROJECT_CREATED",
            title=f"Created project '{valid_name}' ({valid_dialect.upper()})",
            project_id=project_id,
            risk_level="INFO",
        )
        return project_id

    @staticmethod
    def delete_project(project_id: int) -> None:
        """Remove a project and its dependent schemas/comparisons."""
        ProjectModel.delete(project_id)

    @staticmethod
    def get_version_evolution(project_id: int) -> list[dict[str, Any]]:
        """Return chronological schema version metrics for evolution tracking."""
        return SchemaModel.list_for_project_chronological(project_id)


def seed_demo_workspace_if_empty() -> None:
    """Populate realistic sample projects, schemas, comparisons, and reports on fresh boot."""
    if ProjectModel.list_all():
        return

    from services.comparison_service import ComparisonService
    from services.migration_service import MigrationService
    from services.report_service import ReportService
    from services.upload_service import UploadService

    sample_dir = Path(Config.SAMPLE_DATA_FOLDER)
    v1_sql = sample_dir / "version_1" / "ecommerce.sql"
    v2_sql = sample_dir / "version_2" / "ecommerce.sql"
    v3_sql = sample_dir / "version_3" / "ecommerce.sql"
    csv_sample = sample_dir / "sample_schema.csv"

    if not (v1_sql.exists() and v2_sql.exists()):
        return

    upload_service = UploadService()
    comparison_service = ComparisonService()
    migration_service = MigrationService()
    report_service = ReportService()

    # Project 1: E-Commerce Core Platform
    ecom_id = ProjectService.create_project(
        name="E-Commerce Core Platform",
        description="Transactional order management, catalog pricing, and customer ledger schemas.",
        default_dialect="postgres",
        environment="production",
        owner_team="Core Commerce Engineering",
    )

    s1_id = upload_service.register_schema_from_text(
        project_id=ecom_id,
        version_label="v1.0",
        raw_content=v1_sql.read_text(encoding="utf-8"),
        source_format="sql",
        dialect="postgres",
        file_name="ecommerce_v1.sql",
        notes="Baseline production schema with strict customer FK integrity.",
    )
    s2_id = upload_service.register_schema_from_text(
        project_id=ecom_id,
        version_label="v2.0",
        raw_content=v2_sql.read_text(encoding="utf-8"),
        source_format="sql",
        dialect="postgres",
        file_name="ecommerce_v2.sql",
        notes="Proposed refactor dropping email, altering customer_id type, narrowing price precision.",
    )
    if v3_sql.exists():
        s3_id = upload_service.register_schema_from_text(
            project_id=ecom_id,
            version_label="v3.0",
            raw_content=v3_sql.read_text(encoding="utf-8"),
            source_format="sql",
            dialect="postgres",
            file_name="ecommerce_v3.sql",
            notes="Hardened schema restoring orders FK, widening price, and adding payments ledger.",
        )
    else:
        s3_id = None

    comp_1_2 = comparison_service.compare_saved_schemas(
        base_schema_id=s1_id,
        target_schema_id=s2_id,
        comparison_title="E-Commerce Baseline v1.0 → Refactor v2.0",
    )
    migration_service.generate_and_save(comp_1_2, dialect="postgres")
    report_service.generate_pdf_report(comp_1_2)

    if s3_id is not None:
        comp_2_3 = comparison_service.compare_saved_schemas(
            base_schema_id=s2_id,
            target_schema_id=s3_id,
            comparison_title="E-Commerce Refactor v2.0 → Hardened v3.0",
        )
        migration_service.generate_and_save(comp_2_3, dialect="postgres")

    # Project 2: Multi-Tenant Auth (CSV input demo)
    if csv_sample.exists():
        auth_id = ProjectService.create_project(
            name="Identity & API Gateway",
            description="Tenant isolation, user roles, and API credential metadata defined via CSV registry.",
            default_dialect="sqlite",
            environment="staging",
            owner_team="Platform Security",
        )
        upload_service.register_schema_from_text(
            project_id=auth_id,
            version_label="v1.0-csv",
            raw_content=csv_sample.read_text(encoding="utf-8"),
            source_format="csv",
            dialect="sqlite",
            file_name="sample_schema.csv",
            notes="Imported from CSV schema catalog.",
        )
