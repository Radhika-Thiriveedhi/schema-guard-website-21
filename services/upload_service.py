"""Handles schema file uploads, pasted schema text, and SQLite DB inspection."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from config import Config
from models.column_model import ColumnModel
from models.constraint_model import ConstraintModel
from models.project_model import ProjectModel
from models.relationship_model import RelationshipModel
from models.report_model import ReportModel
from models.schema_model import SchemaModel
from models.table_model import TableModel
from parser.parser_factory import ParserFactory
from utils.file_handler import allowed_file, get_file_extension, save_uploaded_bytes
from utils.security import compute_checksum
from utils.validators import (
    validate_dialect,
    validate_schema_text,
    validate_source_format,
    validate_upload_size,
)


class UploadService:
    """Validates, parses, normalizes, and persists uploaded schema versions."""

    def __init__(self) -> None:
        self.parser_factory = ParserFactory()

    def register_schema_from_upload(
        self,
        project_id: int,
        version_label: str,
        file_storage: Any,
        dialect: str = "postgres",
        notes: str = "",
        upload_dir: Path | None = None,
    ) -> int:
        """Process a Flask FileStorage upload (.sql, .json, .csv, or .db/.sqlite)."""
        if not file_storage or not file_storage.filename:
            raise ValueError("No schema file selected.")
        if not allowed_file(file_storage.filename):
            raise ValueError("Unsupported file type. Allowed formats: .sql, .json, .csv, .db, .sqlite.")

        raw_bytes = file_storage.read()
        validate_upload_size(raw_bytes)
        ext = get_file_extension(file_storage.filename)
        safe_name, saved_path = save_uploaded_bytes(raw_bytes, file_storage.filename, upload_dir=upload_dir)

        if ext in ("db", "sqlite", "sqlite3"):
            normalized, exported_json = self.parser_factory.inspect_database_and_normalize(
                saved_path,
                schema_name=f"{safe_name}_{version_label}",
            )
            return self._persist_normalized_schema(
                project_id=project_id,
                version_label=version_label,
                source_format="database",
                dialect="sqlite",
                raw_content=exported_json,
                normalized=normalized,
                file_name=safe_name,
                file_path=str(saved_path),
                notes=notes or f"Inspected SQLite database '{safe_name}' via SQLAlchemy.",
            )

        try:
            text_content = raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            text_content = raw_bytes.decode("latin-1")

        return self.register_schema_from_text(
            project_id=project_id,
            version_label=version_label,
            raw_content=text_content,
            source_format=ext,
            dialect=dialect,
            file_name=safe_name,
            file_path=str(saved_path),
            notes=notes,
        )

    def register_schema_from_text(
        self,
        project_id: int,
        version_label: str,
        raw_content: str,
        source_format: str = "sql",
        dialect: str = "postgres",
        file_name: str = "",
        file_path: str = "",
        notes: str = "",
    ) -> int:
        """Parse pasted or loaded schema content and store extracted tables/columns/constraints."""
        project = ProjectModel.get_by_id(project_id)
        if not project:
            raise ValueError(f"Project #{project_id} was not found.")

        clean_version = (version_label or "").strip()
        if not clean_version:
            raise ValueError("Version label (for example, v1.0 or 2026-12-init) is required.")
        if SchemaModel.get_by_project_and_version(project_id, clean_version):
            raise ValueError(f"Version '{clean_version}' already exists in project '{project['name']}'.")

        valid_fmt = validate_source_format(source_format)
        valid_dialect = validate_dialect(dialect)
        clean_text = validate_schema_text(raw_content)

        normalized = self.parser_factory.parse_and_normalize(
            clean_text,
            source_format=valid_fmt,
            dialect=valid_dialect,
            schema_name=f"{project['slug']}_{clean_version}",
        )
        if not normalized.get("tables"):
            raise ValueError("No tables were extracted from the submitted schema. Check syntax or format.")

        return self._persist_normalized_schema(
            project_id=project_id,
            version_label=clean_version,
            source_format=valid_fmt,
            dialect=valid_dialect,
            raw_content=clean_text,
            normalized=normalized,
            file_name=file_name or f"{project['slug']}_{clean_version}.{valid_fmt}",
            file_path=file_path,
            notes=notes,
        )

    def _persist_normalized_schema(
        self,
        project_id: int,
        version_label: str,
        source_format: str,
        dialect: str,
        raw_content: str,
        normalized: dict[str, Any],
        file_name: str,
        file_path: str,
        notes: str,
    ) -> int:
        checksum = compute_checksum(raw_content)
        schema_id = SchemaModel.create(
            project_id=project_id,
            version_label=version_label,
            source_format=source_format,
            dialect=dialect,
            raw_content=raw_content,
            normalized_schema=normalized,
            checksum=checksum,
            file_name=file_name,
            file_path=file_path,
            notes=notes,
        )

        for tbl_name, tbl_data in normalized.get("tables", {}).items():
            table_id = TableModel.create(
                schema_id=schema_id,
                table_name=tbl_name,
                column_count=len(tbl_data.get("columns", [])),
                primary_key_columns=tbl_data.get("primary_key", []),
                foreign_key_count=len(tbl_data.get("foreign_keys", [])),
                index_count=len(tbl_data.get("indexes", [])),
                comment=tbl_data.get("comment", ""),
            )
            for col in tbl_data.get("columns", []):
                ColumnModel.create(table_id=table_id, schema_id=schema_id, column=col)
            for con in tbl_data.get("constraints", []):
                ConstraintModel.create(table_id=table_id, schema_id=schema_id, constraint=con)

        for rel in normalized.get("relationships", []):
            RelationshipModel.create(schema_id=schema_id, relationship=rel)

        ProjectModel.touch(project_id)
        ReportModel.log_history(
            action_type="SCHEMA_REGISTERED",
            title=f"Registered schema {version_label} ({source_format.upper()} · {dialect.upper()})",
            project_id=project_id,
            schema_id=schema_id,
            risk_level="INFO",
            details={
                "tables": normalized["metadata"]["table_count"],
                "columns": normalized["metadata"]["column_count"],
            },
        )
        return schema_id
