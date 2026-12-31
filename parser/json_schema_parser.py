"""JSON schema definition parser."""
from __future__ import annotations

from typing import Any

from parser.column_parser import parse_dict_column
from parser.constraint_parser import synthesize_column_constraints
from parser.foreign_key_parser import normalize_fk_dict
from utils.json_validator import validate_json_schema
from utils.schema_helpers import normalize_identifier


class JSONSchemaParser:
    """Parse structured JSON schema definitions into an intermediate representation."""

    def parse(self, json_text: str, dialect: str = "postgres", schema_name: str = "uploaded_json_schema") -> dict[str, Any]:
        """Parse and validate a JSON schema string."""
        validation = validate_json_schema(json_text)
        if not validation["is_valid"]:
            raise ValueError("; ".join(validation["errors"]))

        payload = validation["data"] or {}
        effective_dialect = payload.get("dialect") or dialect
        effective_name = payload.get("schema_name") or schema_name
        raw_tables = payload.get("tables", {})
        warnings: list[str] = list(validation["warnings"])

        tables: dict[str, dict[str, Any]] = {}

        if isinstance(raw_tables, dict):
            table_items = list(raw_tables.items())
        else:
            table_items = [
                (tbl.get("name") or tbl.get("table_name") or f"table_{idx}", tbl)
                for idx, tbl in enumerate(raw_tables, start=1)
                if isinstance(tbl, dict)
            ]

        for raw_name, tbl_def in table_items:
            if not isinstance(tbl_def, dict):
                warnings.append(f"Skipped invalid table definition for '{raw_name}'.")
                continue
            table_name = normalize_identifier(raw_name)
            raw_cols = tbl_def.get("columns", [])
            if isinstance(raw_cols, dict):
                col_list = [dict({"name": cname}, **cval) for cname, cval in raw_cols.items() if isinstance(cval, dict)]
            else:
                col_list = [c for c in raw_cols if isinstance(c, dict)]

            columns = [parse_dict_column(c, ordinal_position=idx) for idx, c in enumerate(col_list, start=1)]
            pk_cols = [normalize_identifier(c) for c in (tbl_def.get("primary_key") or [])]
            if not pk_cols:
                pk_cols = [c["name"] for c in columns if c.get("is_primary_key")]
            else:
                for col in columns:
                    if col["name"] in pk_cols:
                        col["is_primary_key"] = True
                        col["nullable"] = False
                        col["is_unique"] = True

            foreign_keys: list[dict[str, Any]] = []
            constraints: list[dict[str, Any]] = []

            for fk_raw in tbl_def.get("foreign_keys", []):
                if isinstance(fk_raw, dict):
                    fk = normalize_fk_dict(fk_raw, table_name)
                    foreign_keys.append(fk)
                    constraints.append(
                        {
                            "name": fk["name"],
                            "type": "FOREIGN KEY",
                            "columns": fk["columns"],
                            "references_table": fk["references_table"],
                            "references_columns": fk["references_columns"],
                            "on_delete": fk["on_delete"],
                            "on_update": fk["on_update"],
                            "expression": None,
                        }
                    )

            for c_raw in tbl_def.get("constraints", []):
                if isinstance(c_raw, dict):
                    constraints.append(
                        {
                            "name": c_raw.get("name") or f"c_{table_name}",
                            "type": str(c_raw.get("type") or "CHECK").upper(),
                            "columns": [normalize_identifier(x) for x in (c_raw.get("columns") or [])],
                            "references_table": c_raw.get("references_table"),
                            "references_columns": c_raw.get("references_columns") or [],
                            "on_delete": c_raw.get("on_delete"),
                            "on_update": c_raw.get("on_update"),
                            "expression": c_raw.get("expression"),
                        }
                    )

            constraints = synthesize_column_constraints(table_name, columns, constraints)

            indexes: list[dict[str, Any]] = []
            for idx_raw in tbl_def.get("indexes", []):
                if isinstance(idx_raw, dict):
                    indexes.append(
                        {
                            "name": idx_raw.get("name") or f"idx_{table_name}",
                            "columns": [normalize_identifier(c) for c in (idx_raw.get("columns") or [])],
                            "is_unique": bool(idx_raw.get("unique") or idx_raw.get("is_unique", False)),
                            "index_type": str(idx_raw.get("index_type") or "BTREE").upper(),
                        }
                    )

            tables[table_name] = {
                "name": table_name,
                "comment": str(tbl_def.get("comment") or ""),
                "columns": columns,
                "constraints": constraints,
                "indexes": indexes,
                "foreign_keys": foreign_keys,
                "primary_key": pk_cols,
            }

        return {
            "schema_name": effective_name,
            "dialect": effective_dialect,
            "source_format": "json",
            "tables": tables,
            "parse_warnings": warnings,
        }
