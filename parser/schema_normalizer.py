"""Normalizes parsed SQL, JSON, CSV, or live DB metadata into SchemaGuard's canonical IR."""
from __future__ import annotations

from typing import Any

from utils.schema_helpers import parse_type_components, summarize_schema_counts


class SchemaNormalizer:
    """Produces a consistent, dialect-aware canonical schema dictionary across input formats."""

    def normalize(self, parsed_schema: dict[str, Any]) -> dict[str, Any]:
        """Normalize tables, columns, constraints, indexes, relationships, and metadata counts."""
        raw_tables = parsed_schema.get("tables", {})
        dialect = parsed_schema.get("dialect", "postgres")
        source_format = parsed_schema.get("source_format", "sql")
        schema_name = parsed_schema.get("schema_name", "schema")
        warnings: list[str] = list(parsed_schema.get("parse_warnings", []))

        normalized_tables: dict[str, dict[str, Any]] = {}
        relationships: list[dict[str, Any]] = []

        for tbl_name, tbl_data in raw_tables.items():
            cols = []
            for idx, col in enumerate(tbl_data.get("columns", []), start=1):
                type_info = parse_type_components(col.get("raw_type") or col.get("canonical_type") or "TEXT")
                cols.append(
                    {
                        "name": col["name"],
                        "raw_type": type_info["raw_type"],
                        "canonical_type": type_info["canonical_type"],
                        "base_type": type_info["base_type"],
                        "length": col.get("length") if col.get("length") is not None else type_info["length"],
                        "precision": col.get("precision") if col.get("precision") is not None else type_info["precision"],
                        "scale": col.get("scale") if col.get("scale") is not None else type_info["scale"],
                        "bit_width": col.get("bit_width") if col.get("bit_width") is not None else type_info["bit_width"],
                        "nullable": bool(col.get("nullable", True)),
                        "is_primary_key": bool(col.get("is_primary_key", False)),
                        "is_unique": bool(col.get("is_unique", False)),
                        "is_auto_increment": bool(col.get("is_auto_increment", False)),
                        "default_value": col.get("default_value"),
                        "check_expression": col.get("check_expression"),
                        "ordinal_position": int(col.get("ordinal_position", idx)),
                    }
                )

            pk_cols = list(tbl_data.get("primary_key") or [c["name"] for c in cols if c["is_primary_key"]])
            constraints = list(tbl_data.get("constraints", []))
            indexes = list(tbl_data.get("indexes", []))
            foreign_keys = list(tbl_data.get("foreign_keys", []))

            normalized_tables[tbl_name] = {
                "name": tbl_name,
                "comment": tbl_data.get("comment", ""),
                "columns": cols,
                "constraints": constraints,
                "indexes": indexes,
                "foreign_keys": foreign_keys,
                "primary_key": pk_cols,
            }

        # Build relationship edge inventory and detect orphaned foreign key targets
        table_lookup = {name.lower(): name for name in normalized_tables}
        for tbl_name, tbl in normalized_tables.items():
            for fk in tbl["foreign_keys"]:
                target_raw = fk.get("references_table", "")
                canonical_target = table_lookup.get(target_raw.lower(), target_raw)
                is_orphaned = target_raw.lower() not in table_lookup
                if is_orphaned:
                    warnings.append(
                        f"Orphaned foreign key '{fk['name']}' on '{tbl_name}' references missing table '{target_raw}'."
                    )
                else:
                    target_cols = [c["name"] for c in normalized_tables[canonical_target]["columns"]]
                    for ref_col in fk.get("references_columns", []):
                        if ref_col not in target_cols:
                            is_orphaned = True
                            warnings.append(
                                f"Foreign key '{fk['name']}' on '{tbl_name}' references missing column "
                                f"'{canonical_target}.{ref_col}'."
                            )

                src_cols = fk.get("columns", [])
                # Check if source FK columns are uniquely constrained (1-to-1 vs many-to-one)
                is_one_to_one = len(src_cols) == 1 and any(
                    c["name"] == src_cols[0] and (c["is_primary_key"] or c["is_unique"])
                    for c in tbl["columns"]
                )
                relationships.append(
                    {
                        "constraint_name": fk["name"],
                        "source_table": tbl_name,
                        "source_columns": src_cols,
                        "target_table": canonical_target,
                        "target_columns": fk.get("references_columns", []),
                        "cardinality": "one-to-one" if is_one_to_one else "many-to-one",
                        "on_delete": fk.get("on_delete", "NO ACTION") or "NO ACTION",
                        "on_update": fk.get("on_update", "NO ACTION") or "NO ACTION",
                        "is_orphaned": is_orphaned,
                    }
                )

        normalized = {
            "schema_name": schema_name,
            "dialect": dialect,
            "source_format": source_format,
            "tables": normalized_tables,
            "relationships": relationships,
            "parse_warnings": warnings,
        }
        normalized["metadata"] = summarize_schema_counts(normalized)
        return normalized
