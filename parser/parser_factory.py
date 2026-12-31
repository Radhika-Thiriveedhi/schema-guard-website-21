"""Parser factory dispatching SQL, JSON, CSV, and live SQLAlchemy DB inspection."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, inspect

from parser.column_parser import parse_dict_column
from parser.constraint_parser import synthesize_column_constraints
from parser.csv_schema_parser import CSVSchemaParser
from parser.json_schema_parser import JSONSchemaParser
from parser.schema_normalizer import SchemaNormalizer
from parser.sql_parser import SQLSchemaParser


class SQLAlchemyDatabaseInspector:
    """Read-only database schema metadata extractor using SQLAlchemy Inspector."""

    def inspect_sqlite_file(self, db_path: Path, schema_name: str = "inspected_sqlite_db") -> tuple[dict[str, Any], str]:
        """Extract normalized table/column/constraint metadata from an uploaded SQLite database."""
        engine = create_engine(f"sqlite:///{Path(db_path).resolve()}")
        try:
            inspector = inspect(engine)
            tables: dict[str, dict[str, Any]] = {}

            for tbl_name in inspector.get_table_names():
                if tbl_name.startswith("sqlite_"):
                    continue
                pk_info = inspector.get_pk_constraint(tbl_name) or {}
                pk_cols = pk_info.get("constrained_columns") or []

                uniques = inspector.get_unique_constraints(tbl_name) or []
                unique_single_cols = {
                    uq["column_names"][0] for uq in uniques if len(uq.get("column_names") or []) == 1
                }

                columns: list[dict[str, Any]] = []
                for pos, col in enumerate(inspector.get_columns(tbl_name), start=1):
                    col_name = col["name"]
                    columns.append(
                        parse_dict_column(
                            {
                                "name": col_name,
                                "type": str(col["type"]),
                                "nullable": bool(col.get("nullable", True)),
                                "primary_key": col_name in pk_cols,
                                "unique": col_name in pk_cols or col_name in unique_single_cols,
                                "default": col.get("default"),
                            },
                            ordinal_position=pos,
                        )
                    )

                foreign_keys: list[dict[str, Any]] = []
                constraints: list[dict[str, Any]] = []
                for fk in inspector.get_foreign_keys(tbl_name) or []:
                    fk_obj = {
                        "name": fk.get("name") or f"fk_{tbl_name}_{'_'.join(fk.get('constrained_columns', []))}",
                        "columns": fk.get("constrained_columns") or [],
                        "references_table": fk.get("referred_table") or "",
                        "references_columns": fk.get("referred_columns") or [],
                        "on_delete": (fk.get("options") or {}).get("ondelete", "NO ACTION"),
                        "on_update": (fk.get("options") or {}).get("onupdate", "NO ACTION"),
                    }
                    foreign_keys.append(fk_obj)
                    constraints.append(
                        {
                            "name": fk_obj["name"],
                            "type": "FOREIGN KEY",
                            "columns": fk_obj["columns"],
                            "references_table": fk_obj["references_table"],
                            "references_columns": fk_obj["references_columns"],
                            "on_delete": fk_obj["on_delete"],
                            "on_update": fk_obj["on_update"],
                            "expression": None,
                        }
                    )

                for uq in uniques:
                    constraints.append(
                        {
                            "name": uq.get("name") or f"uq_{tbl_name}",
                            "type": "UNIQUE",
                            "columns": uq.get("column_names") or [],
                            "references_table": None,
                            "references_columns": [],
                            "on_delete": None,
                            "on_update": None,
                            "expression": None,
                        }
                    )

                indexes: list[dict[str, Any]] = []
                for idx in inspector.get_indexes(tbl_name) or []:
                    indexes.append(
                        {
                            "name": idx.get("name") or f"idx_{tbl_name}",
                            "columns": idx.get("column_names") or [],
                            "is_unique": bool(idx.get("unique", False)),
                            "index_type": "BTREE",
                        }
                    )

                constraints = synthesize_column_constraints(table_name=tbl_name, columns=columns, existing_constraints=constraints)
                tables[tbl_name] = {
                    "name": tbl_name,
                    "comment": "",
                    "columns": columns,
                    "constraints": constraints,
                    "indexes": indexes,
                    "foreign_keys": foreign_keys,
                    "primary_key": pk_cols,
                }

            parsed = {
                "schema_name": schema_name,
                "dialect": "sqlite",
                "source_format": "database",
                "tables": tables,
                "parse_warnings": [],
            }
            exported_json = json.dumps({"schema_name": schema_name, "dialect": "sqlite", "tables": tables}, indent=2)
            return parsed, exported_json
        finally:
            engine.dispose()


class ParserFactory:
    """Factory returning normalized schema structures from SQL, JSON, CSV, or SQLite DB inputs."""

    def __init__(self) -> None:
        self.sql_parser = SQLSchemaParser()
        self.json_parser = JSONSchemaParser()
        self.csv_parser = CSVSchemaParser()
        self.db_inspector = SQLAlchemyDatabaseInspector()
        self.normalizer = SchemaNormalizer()

    def parse_and_normalize(
        self,
        content: str,
        source_format: str = "sql",
        dialect: str = "postgres",
        schema_name: str = "schema",
    ) -> dict[str, Any]:
        """Parse raw schema text and return the canonical NormalizedSchema dictionary."""
        fmt = source_format.lower().strip()
        if fmt == "sql":
            parsed = self.sql_parser.parse(content, dialect=dialect, schema_name=schema_name)
        elif fmt == "json":
            parsed = self.json_parser.parse(content, dialect=dialect, schema_name=schema_name)
        elif fmt == "csv":
            parsed = self.csv_parser.parse(content, dialect=dialect, schema_name=schema_name)
        else:
            raise ValueError(f"Unsupported text schema format: {source_format}")
        return self.normalizer.normalize(parsed)

    def inspect_database_and_normalize(self, db_path: Path, schema_name: str = "inspected_db") -> tuple[dict[str, Any], str]:
        """Inspect a SQLite database file read-only and return (normalized_schema, exported_json)."""
        parsed, exported_json = self.db_inspector.inspect_sqlite_file(db_path, schema_name=schema_name)
        return self.normalizer.normalize(parsed), exported_json
