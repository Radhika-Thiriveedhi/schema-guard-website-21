"""CSV schema definition parser powered by Pandas."""
from __future__ import annotations

import io
from typing import Any

import pandas as pd

from parser.column_parser import parse_dict_column
from parser.constraint_parser import synthesize_column_constraints
from utils.schema_helpers import normalize_identifier


def _parse_bool(val: Any, default: bool = False) -> bool:
    if pd.isna(val):
        return default
    if isinstance(val, bool):
        return val
    text = str(val).strip().lower()
    if text in ("true", "1", "yes", "y", "t"):
        return True
    if text in ("false", "0", "no", "n", "f", ""):
        return False
    return default


class CSVSchemaParser:
    """Parse tabular CSV schema definitions into intermediate table metadata using Pandas."""

    REQUIRED_COLUMNS = {"table_name", "column_name", "data_type"}

    def parse(self, csv_text: str, dialect: str = "postgres", schema_name: str = "uploaded_csv_schema") -> dict[str, Any]:
        """Read CSV schema rows via Pandas DataFrame and assemble table structures."""
        try:
            df = pd.read_csv(io.StringIO(csv_text))
        except Exception as exc:
            raise ValueError(f"Unable to parse CSV schema: {exc}") from exc

        if df.empty:
            raise ValueError("CSV schema file contains no rows.")

        df.columns = [str(c).strip().lower() for c in df.columns]
        missing = self.REQUIRED_COLUMNS - set(df.columns)
        if missing:
            raise ValueError(f"CSV schema is missing required column(s): {', '.join(sorted(missing))}")

        tables: dict[str, dict[str, Any]] = {}
        warnings: list[str] = []

        for table_raw, group in df.groupby("table_name", sort=False):
            table_name = normalize_identifier(str(table_raw))
            if not table_name:
                warnings.append("Encountered row with blank table_name; skipped.")
                continue

            columns: list[dict[str, Any]] = []
            foreign_keys: list[dict[str, Any]] = []
            constraints: list[dict[str, Any]] = []
            pk_cols: list[str] = []

            for pos, (_, row) in enumerate(group.iterrows(), start=1):
                col_name = normalize_identifier(str(row.get("column_name", "")))
                if not col_name:
                    continue
                is_pk = _parse_bool(row.get("is_primary_key"), default=False)
                is_nullable = _parse_bool(row.get("is_nullable"), default=not is_pk)
                is_unique = _parse_bool(row.get("is_unique"), default=is_pk)
                default_val = None if pd.isna(row.get("default_value")) else str(row.get("default_value")).strip() or None

                col_dict = parse_dict_column(
                    {
                        "name": col_name,
                        "type": str(row.get("data_type", "TEXT")),
                        "nullable": is_nullable,
                        "primary_key": is_pk,
                        "unique": is_unique,
                        "default": default_val,
                    },
                    ordinal_position=pos,
                )
                columns.append(col_dict)
                if is_pk:
                    pk_cols.append(col_name)

                ref_table = row.get("references_table")
                if not pd.isna(ref_table) and str(ref_table).strip():
                    target_tbl = normalize_identifier(str(ref_table))
                    ref_col_raw = row.get("references_column")
                    target_col = (
                        normalize_identifier(str(ref_col_raw))
                        if not pd.isna(ref_col_raw) and str(ref_col_raw).strip()
                        else col_name
                    )
                    cname_raw = row.get("constraint_name")
                    cname = (
                        str(cname_raw).strip()
                        if not pd.isna(cname_raw) and str(cname_raw).strip()
                        else f"fk_{table_name}_{col_name}_{target_tbl}"
                    )
                    fk_obj = {
                        "name": cname,
                        "columns": [col_name],
                        "references_table": target_tbl,
                        "references_columns": [target_col],
                        "on_delete": "NO ACTION",
                        "on_update": "NO ACTION",
                    }
                    foreign_keys.append(fk_obj)
                    constraints.append(
                        {
                            "name": cname,
                            "type": "FOREIGN KEY",
                            "columns": [col_name],
                            "references_table": target_tbl,
                            "references_columns": [target_col],
                            "on_delete": "NO ACTION",
                            "on_update": "NO ACTION",
                            "expression": None,
                        }
                    )

            constraints = synthesize_column_constraints(table_name, columns, constraints)
            tables[table_name] = {
                "name": table_name,
                "comment": "",
                "columns": columns,
                "constraints": constraints,
                "indexes": [],
                "foreign_keys": foreign_keys,
                "primary_key": pk_cols,
            }

        return {
            "schema_name": schema_name,
            "dialect": dialect,
            "source_format": "csv",
            "tables": tables,
            "parse_warnings": warnings,
        }
