"""Table-level and column-level constraint extraction helpers."""
from __future__ import annotations

from typing import Any

from sqlglot import exp

from parser.foreign_key_parser import parse_sqlglot_foreign_key
from utils.schema_helpers import normalize_identifier


def parse_table_constraint_node(
    node: exp.Expression,
    table_name: str,
    dialect: str = "postgres",
    explicit_name: str | None = None,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Parse a SQLGlot table constraint expression into (constraint_dict, fk_dict)."""
    read_dialect = None if dialect == "generic" else dialect

    if isinstance(node, exp.Constraint):
        cname = normalize_identifier(node.name) or explicit_name
        inner_list = node.expressions or []
        if inner_list:
            return parse_table_constraint_node(inner_list[0], table_name, dialect, explicit_name=cname)
        return None, None

    if isinstance(node, exp.PrimaryKey):
        cols = [normalize_identifier(c.name) for c in (node.expressions or []) if hasattr(c, "name")]
        cname = explicit_name or f"pk_{table_name}"
        return {
            "name": cname,
            "type": "PRIMARY KEY",
            "columns": cols,
            "references_table": None,
            "references_columns": [],
            "on_delete": None,
            "on_update": None,
            "expression": None,
        }, None

    if isinstance(node, exp.UniqueColumnConstraint):
        cols: list[str] = []
        if isinstance(node.this, exp.Schema):
            cols = [normalize_identifier(c.name) for c in (node.this.expressions or []) if hasattr(c, "name")]
        elif node.expressions:
            cols = [normalize_identifier(c.name) for c in node.expressions if hasattr(c, "name")]
        cname = explicit_name or f"uq_{table_name}_{'_'.join(cols)}"
        return {
            "name": cname,
            "type": "UNIQUE",
            "columns": cols,
            "references_table": None,
            "references_columns": [],
            "on_delete": None,
            "on_update": None,
            "expression": None,
        }, None

    if isinstance(node, exp.ForeignKey):
        fk = parse_sqlglot_foreign_key(node, table_name, constraint_name=explicit_name)
        if not fk:
            return None, None
        constraint = {
            "name": fk["name"],
            "type": "FOREIGN KEY",
            "columns": fk["columns"],
            "references_table": fk["references_table"],
            "references_columns": fk["references_columns"],
            "on_delete": fk["on_delete"],
            "on_update": fk["on_update"],
            "expression": None,
        }
        return constraint, fk

    if isinstance(node, exp.CheckColumnConstraint):
        expr_sql = node.this.sql(dialect=read_dialect) if node.this is not None else ""
        cname = explicit_name or f"chk_{table_name}"
        return {
            "name": cname,
            "type": "CHECK",
            "columns": [],
            "references_table": None,
            "references_columns": [],
            "on_delete": None,
            "on_update": None,
            "expression": expr_sql,
        }, None

    return None, None


def synthesize_column_constraints(table_name: str, columns: list[dict[str, Any]], existing_constraints: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Ensure inline column constraints (PK, UNIQUE, CHECK, inline FK) are captured in table constraints."""
    constraints = list(existing_constraints)
    existing_keys = {(c["type"], tuple(c["columns"]), c.get("references_table")) for c in constraints}

    pk_cols = [c["name"] for c in columns if c.get("is_primary_key")]
    if pk_cols and not any(c["type"] == "PRIMARY KEY" for c in constraints):
        constraints.append(
            {
                "name": f"pk_{table_name}",
                "type": "PRIMARY KEY",
                "columns": pk_cols,
                "references_table": None,
                "references_columns": [],
                "on_delete": None,
                "on_update": None,
                "expression": None,
            }
        )

    for col in columns:
        col_name = col["name"]
        if col.get("is_unique") and not col.get("is_primary_key"):
            key = ("UNIQUE", (col_name,), None)
            if key not in existing_keys:
                constraints.append(
                    {
                        "name": f"uq_{table_name}_{col_name}",
                        "type": "UNIQUE",
                        "columns": [col_name],
                        "references_table": None,
                        "references_columns": [],
                        "on_delete": None,
                        "on_update": None,
                        "expression": None,
                    }
                )
                existing_keys.add(key)

        if col.get("check_expression"):
            key = ("CHECK", (col_name,), None)
            if key not in existing_keys:
                constraints.append(
                    {
                        "name": f"chk_{table_name}_{col_name}",
                        "type": "CHECK",
                        "columns": [col_name],
                        "references_table": None,
                        "references_columns": [],
                        "on_delete": None,
                        "on_update": None,
                        "expression": col["check_expression"],
                    }
                )
                existing_keys.add(key)

    return constraints
