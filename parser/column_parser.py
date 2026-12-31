"""Column-level AST and dictionary parsing helpers."""
from __future__ import annotations

from typing import Any

from sqlglot import exp

from utils.schema_helpers import normalize_identifier, parse_type_components


def parse_sqlglot_column_def(col_def: exp.ColumnDef, ordinal_position: int = 1, dialect: str = "postgres") -> dict[str, Any]:
    """Extract normalized column metadata and inline constraints from a SQLGlot ColumnDef node."""
    col_name = normalize_identifier(col_def.name)
    kind_node = col_def.args.get("kind")
    read_dialect = None if dialect == "generic" else dialect
    raw_type = kind_node.sql(dialect=read_dialect) if kind_node is not None else "TEXT"
    type_info = parse_type_components(raw_type)

    nullable = True
    is_primary_key = False
    is_unique = False
    is_auto_increment = any(kw in raw_type.upper() for kw in ("SERIAL", "BIGSERIAL", "IDENTITY"))
    default_value: str | None = None
    check_expression: str | None = None
    inline_fk: dict[str, Any] | None = None

    for constraint in col_def.constraints or []:
        kind = constraint.kind if isinstance(constraint, exp.ColumnConstraint) else constraint
        if isinstance(kind, exp.PrimaryKeyColumnConstraint):
            is_primary_key = True
            nullable = False
            is_unique = True
        elif isinstance(kind, exp.NotNullColumnConstraint):
            # In SQLGlot, 'NULL' column constraint uses NotNullColumnConstraint(allow_null=True)
            allow_null = bool(kind.args.get("allow_null", False))
            nullable = allow_null
        elif isinstance(kind, exp.UniqueColumnConstraint):
            is_unique = True
        elif isinstance(kind, exp.AutoIncrementColumnConstraint):
            is_auto_increment = True
        elif isinstance(kind, exp.DefaultColumnConstraint):
            default_expr = kind.this
            default_value = default_expr.sql(dialect=read_dialect) if default_expr is not None else None
        elif isinstance(kind, exp.CheckColumnConstraint):
            check_expr = kind.this
            check_expression = check_expr.sql(dialect=read_dialect) if check_expr is not None else None
        elif isinstance(kind, exp.Reference):
            ref_schema = kind.this
            if isinstance(ref_schema, exp.Schema) and isinstance(ref_schema.this, exp.Table):
                ref_table = normalize_identifier(ref_schema.this.name)
                ref_cols = [normalize_identifier(c.name) for c in (ref_schema.expressions or []) if hasattr(c, "name")]
                on_delete, on_update = _extract_reference_actions(kind)
                inline_fk = {
                    "name": f"fk_{col_name}_{ref_table}",
                    "columns": [col_name],
                    "references_table": ref_table,
                    "references_columns": ref_cols or [col_name],
                    "on_delete": on_delete,
                    "on_update": on_update,
                }
        elif isinstance(kind, exp.GeneratedAsIdentityColumnConstraint):
            is_auto_increment = True

    return {
        "name": col_name,
        "raw_type": type_info["raw_type"],
        "canonical_type": type_info["canonical_type"],
        "base_type": type_info["base_type"],
        "length": type_info["length"],
        "precision": type_info["precision"],
        "scale": type_info["scale"],
        "bit_width": type_info["bit_width"],
        "nullable": nullable,
        "is_primary_key": is_primary_key,
        "is_unique": is_unique,
        "is_auto_increment": is_auto_increment,
        "default_value": default_value,
        "check_expression": check_expression,
        "ordinal_position": ordinal_position,
        "inline_fk": inline_fk,
    }


def _extract_reference_actions(ref_node: exp.Reference) -> tuple[str, str]:
    """Parse ON DELETE and ON UPDATE options from a SQLGlot Reference node."""
    on_delete = "NO ACTION"
    on_update = "NO ACTION"
    for opt in ref_node.args.get("options") or []:
        opt_str = str(opt).upper()
        if "ON DELETE" in opt_str:
            on_delete = opt_str.replace("ON DELETE", "").strip() or "NO ACTION"
        elif "ON UPDATE" in opt_str:
            on_update = opt_str.replace("ON UPDATE", "").strip() or "NO ACTION"
    return on_delete, on_update


def parse_dict_column(col_data: dict[str, Any], ordinal_position: int = 1) -> dict[str, Any]:
    """Convert a JSON/CSV dictionary column specification into normalized column fields."""
    col_name = normalize_identifier(col_data.get("name") or col_data.get("column_name"))
    raw_type = str(col_data.get("type") or col_data.get("data_type") or "TEXT").strip()
    type_info = parse_type_components(raw_type)

    is_pk = bool(col_data.get("primary_key") or col_data.get("is_primary_key", False))
    is_unique = bool(col_data.get("unique") or col_data.get("is_unique", False) or is_pk)
    if "nullable" in col_data:
        nullable = bool(col_data["nullable"])
    elif "is_nullable" in col_data:
        nullable = bool(col_data["is_nullable"])
    else:
        nullable = not is_pk
    if is_pk:
        nullable = False

    default_val = col_data.get("default") if "default" in col_data else col_data.get("default_value")
    if default_val is not None:
        default_val = str(default_val)

    check_expr = col_data.get("check") or col_data.get("check_expression")

    return {
        "name": col_name,
        "raw_type": type_info["raw_type"],
        "canonical_type": type_info["canonical_type"],
        "base_type": type_info["base_type"],
        "length": col_data.get("length", type_info["length"]),
        "precision": col_data.get("precision", type_info["precision"]),
        "scale": col_data.get("scale", type_info["scale"]),
        "bit_width": type_info["bit_width"],
        "nullable": nullable,
        "is_primary_key": is_pk,
        "is_unique": is_unique,
        "is_auto_increment": bool(col_data.get("auto_increment") or col_data.get("is_auto_increment", False)),
        "default_value": default_val,
        "check_expression": str(check_expr) if check_expr else None,
        "ordinal_position": int(col_data.get("ordinal_position", ordinal_position)),
    }
