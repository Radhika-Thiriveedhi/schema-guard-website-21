"""Service for querying, analyzing, and exporting stored schema versions."""
from __future__ import annotations

import json
from typing import Any, Optional

import pandas as pd

from analyzer.analysis_engine import AnalysisEngine
from models.schema_model import SchemaModel


class SchemaService:
    """Retrieves schema details, Pandas column matrices, and export payloads."""

    def __init__(self) -> None:
        self.analysis_engine = AnalysisEngine()

    def list_schemas(self, project_id: Optional[int] = None) -> list[dict[str, Any]]:
        """List stored schema versions optionally filtered by project."""
        return SchemaModel.list_all(project_id=project_id)

    def get_schema_details(self, schema_id: int) -> Optional[dict[str, Any]]:
        """Fetch a schema snapshot enriched with structural analysis and hygiene warnings."""
        schema = SchemaModel.get_by_id(schema_id)
        if not schema:
            return None
        normalized = schema.get("normalized", {})
        schema["analysis"] = self.analysis_engine.analyze_schema(normalized)
        return schema

    def build_structure_dataframe(self, schema_id: int) -> pd.DataFrame:
        """Build a Pandas DataFrame of every column in the schema for structured exploration/export."""
        schema = SchemaModel.get_by_id(schema_id)
        if not schema:
            return pd.DataFrame()
        rows: list[dict[str, Any]] = []
        for tbl_name, tbl in schema.get("normalized", {}).get("tables", {}).items():
            fk_cols = {c for fk in tbl.get("foreign_keys", []) for c in fk.get("columns", [])}
            for col in tbl.get("columns", []):
                rows.append(
                    {
                        "table_name": tbl_name,
                        "ordinal": col.get("ordinal_position", 0),
                        "column_name": col["name"],
                        "raw_type": col.get("raw_type", ""),
                        "base_type": col.get("base_type", ""),
                        "nullable": "NULL" if col.get("nullable", True) else "NOT NULL",
                        "is_primary_key": bool(col.get("is_primary_key", False)),
                        "is_foreign_key": col["name"] in fk_cols,
                        "is_unique": bool(col.get("is_unique", False)),
                        "default_value": col.get("default_value") or "—",
                    }
                )
        return pd.DataFrame(rows)

    def export_normalized_json(self, schema_id: int) -> str:
        """Export normalized schema IR as formatted JSON."""
        schema = SchemaModel.get_by_id(schema_id)
        if not schema:
            raise ValueError("Schema not found.")
        return json.dumps(schema.get("normalized", {}), indent=2)

    def export_schema_csv(self, schema_id: int) -> str:
        """Export normalized schema structure as CSV via Pandas."""
        df = self.build_structure_dataframe(schema_id)
        return df.to_csv(index=False)

    def delete_schema(self, schema_id: int) -> None:
        """Delete a schema version."""
        SchemaModel.delete(schema_id)
