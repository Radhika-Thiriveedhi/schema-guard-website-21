"""SQL DDL schema parser powered by SQLGlot (static AST analysis only)."""
from __future__ import annotations

from typing import Any

import sqlglot
from sqlglot import exp

from parser.create_table_parser import (
    apply_alter_table_statement,
    parse_create_index_statement,
    parse_create_table_statement,
)
from utils.sql_validator import validate_sql_schema


class SQLSchemaParser:
    """Parse SQL schema files into an intermediate schema representation using SQLGlot."""

    def parse(self, sql_text: str, dialect: str = "postgres", schema_name: str = "uploaded_sql_schema") -> dict[str, Any]:
        """Parse SQL DDL statements without executing them against any database."""
        validation = validate_sql_schema(sql_text, dialect=dialect)
        if not validation["is_valid"]:
            raise ValueError("; ".join(validation["errors"]))

        read_dialect = None if dialect == "generic" else dialect
        statements = sqlglot.parse(sql_text, read=read_dialect)

        tables: dict[str, dict[str, Any]] = {}
        warnings: list[str] = list(validation["warnings"])

        for stmt in statements:
            if stmt is None:
                continue
            if isinstance(stmt, exp.Create):
                kind = str(stmt.args.get("kind", "")).upper()
                if kind == "TABLE" or isinstance(stmt.this, exp.Schema):
                    tbl = parse_create_table_statement(stmt, dialect=dialect)
                    if tbl and tbl["name"]:
                        tables[tbl["name"]] = tbl
                elif kind == "INDEX" or isinstance(stmt.this, exp.Index):
                    idx_res = parse_create_index_statement(stmt)
                    if idx_res:
                        target_table, idx_obj = idx_res
                        if target_table in tables:
                            tables[target_table]["indexes"].append(idx_obj)
                        else:
                            warnings.append(
                                f"Index '{idx_obj['name']}' references table '{target_table}' which was not defined earlier."
                            )
            elif isinstance(stmt, exp.Alter):
                apply_alter_table_statement(stmt, tables, dialect=dialect)
            elif isinstance(stmt, exp.Drop):
                warnings.append("Encountered DROP statement in schema snapshot; snapshots should declare current state.")

        return {
            "schema_name": schema_name,
            "dialect": dialect,
            "source_format": "sql",
            "tables": tables,
            "parse_warnings": warnings,
        }
