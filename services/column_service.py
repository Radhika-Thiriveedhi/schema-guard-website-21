"""Service for searching and summarizing column properties across schemas."""
from __future__ import annotations

from typing import Any

from models.column_model import ColumnModel


class ColumnService:
    """Provides column search and filtering across stored schemas."""

    @staticmethod
    def list_columns_for_schema(schema_id: int, search: str = "") -> list[dict[str, Any]]:
        """Return columns for a schema optionally filtered by column or table name."""
        cols = ColumnModel.list_by_schema(schema_id)
        q = (search or "").strip().lower()
        if not q:
            return cols
        return [
            c
            for c in cols
            if q in c["column_name"].lower() or q in c["table_name"].lower() or q in c["raw_type"].lower()
        ]
