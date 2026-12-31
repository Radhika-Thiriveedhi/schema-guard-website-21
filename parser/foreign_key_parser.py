"""Foreign key extraction helpers for SQLGlot AST nodes and dict definitions."""
from __future__ import annotations

from typing import Any, Optional

from sqlglot import exp

from utils.schema_helpers import normalize_identifier


def parse_sqlglot_foreign_key(
    fk_node: exp.ForeignKey,
    table_name: str,
    constraint_name: Optional[str] = None,
) -> Optional[dict[str, Any]]:
    """Extract normalized foreign key metadata from a SQLGlot ForeignKey node."""
    src_cols = [normalize_identifier(c.name) for c in (fk_node.expressions or []) if hasattr(c, "name")]
    ref = fk_node.args.get("reference")
    if not isinstance(ref, exp.Reference):
        return None
    ref_schema = ref.this
    if not isinstance(ref_schema, exp.Schema) or not isinstance(ref_schema.this, exp.Table):
        return None

    ref_table = normalize_identifier(ref_schema.this.name)
    ref_cols = [normalize_identifier(c.name) for c in (ref_schema.expressions or []) if hasattr(c, "name")]

    on_delete = "NO ACTION"
    on_update = "NO ACTION"
    for opt in ref.args.get("options") or []:
        opt_str = str(opt).upper()
        if "ON DELETE" in opt_str:
            on_delete = opt_str.replace("ON DELETE", "").strip() or "NO ACTION"
        elif "ON UPDATE" in opt_str:
            on_update = opt_str.replace("ON UPDATE", "").strip() or "NO ACTION"

    generated_name = constraint_name or f"fk_{table_name}_{'_'.join(src_cols) or 'ref'}_{ref_table}"
    return {
        "name": generated_name,
        "columns": src_cols,
        "references_table": ref_table,
        "references_columns": ref_cols or src_cols,
        "on_delete": on_delete,
        "on_update": on_update,
    }


def normalize_fk_dict(fk_data: dict[str, Any], table_name: str) -> dict[str, Any]:
    """Normalize a dictionary-based foreign key record."""
    cols = fk_data.get("columns") or ([fk_data["column"]] if fk_data.get("column") else [])
    ref_table = normalize_identifier(fk_data.get("references_table") or fk_data.get("ref_table"))
    ref_cols = fk_data.get("references_columns") or (
        [fk_data["references_column"]] if fk_data.get("references_column") else cols
    )
    name = fk_data.get("name") or fk_data.get("constraint_name") or f"fk_{table_name}_{'_'.join(cols)}_{ref_table}"
    return {
        "name": str(name),
        "columns": [normalize_identifier(c) for c in cols],
        "references_table": ref_table,
        "references_columns": [normalize_identifier(c) for c in ref_cols],
        "on_delete": str(fk_data.get("on_delete") or "NO ACTION").upper(),
        "on_update": str(fk_data.get("on_update") or "NO ACTION").upper(),
    }
