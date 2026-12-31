"""Service for inspecting extracted tables and cross-version table history."""
from __future__ import annotations

from typing import Any, Optional

from models.column_model import ColumnModel
from models.constraint_model import ConstraintModel
from models.relationship_model import RelationshipModel
from models.schema_model import SchemaModel
from models.table_model import TableModel


class TableService:
    """Retrieves table records, columns, constraints, relationships, and version history."""

    @staticmethod
    def list_tables_for_schema(schema_id: int) -> list[dict[str, Any]]:
        """Return all extracted tables for a schema."""
        return TableModel.list_by_schema(schema_id)

    @staticmethod
    def get_table_details(table_id: int) -> Optional[dict[str, Any]]:
        """Return full column, constraint, relationship, and history metadata for one table."""
        table = TableModel.get_by_id(table_id)
        if not table:
            return None

        schema = SchemaModel.get_by_id(table["schema_id"])
        columns = ColumnModel.list_by_table(table_id)
        constraints = ConstraintModel.list_by_table(table_id)
        all_rels = RelationshipModel.list_by_schema(table["schema_id"])

        outbound_rels = [r for r in all_rels if r["source_table"] == table["table_name"]]
        inbound_rels = [r for r in all_rels if r["target_table"] == table["table_name"]]
        indexes = []
        if schema:
            tbl_norm = schema.get("normalized", {}).get("tables", {}).get(table["table_name"], {})
            indexes = tbl_norm.get("indexes", [])

        version_history = TableModel.find_across_project(table["project_id"], table["table_name"])

        return {
            "table": table,
            "schema": schema,
            "columns": columns,
            "constraints": constraints,
            "indexes": indexes,
            "outbound_relationships": outbound_rels,
            "inbound_relationships": inbound_rels,
            "version_history": version_history,
        }
