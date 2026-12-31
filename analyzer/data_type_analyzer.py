"""Data type inspection and cross-version type transition safety analyzer."""
from __future__ import annotations

from typing import Any

from utils.constants import SAFE_TYPE_COERCIONS


class DataTypeAnalyzer:
    """Evaluates SQL data type compatibility, widening, narrowing, and breaking conversions."""

    def inspect_column_type(self, column: dict[str, Any]) -> dict[str, Any]:
        """Return structured metadata describing a column's type characteristics."""
        return {
            "column_name": column["name"],
            "raw_type": column.get("raw_type", "TEXT"),
            "canonical_type": column.get("canonical_type", "text"),
            "base_type": column.get("base_type", "text"),
            "length": column.get("length"),
            "precision": column.get("precision"),
            "scale": column.get("scale"),
            "bit_width": column.get("bit_width"),
        }

    def classify_type_transition(self, old_col: dict[str, Any], new_col: dict[str, Any]) -> dict[str, Any]:
        """Classify a data type change between old_col and new_col."""
        old_raw = (old_col.get("raw_type") or "").strip().lower()
        new_raw = (new_col.get("raw_type") or "").strip().lower()
        old_base = old_col.get("base_type", "text")
        new_base = new_col.get("base_type", "text")

        if old_raw == new_raw:
            return {"status": "IDENTICAL", "is_breaking": False, "is_data_loss": False, "reason": "Data type unchanged."}

        # Same type family comparison
        if old_base == new_base:
            old_len = old_col.get("length")
            new_len = new_col.get("length")
            if old_len is not None and new_len is not None:
                if new_len < old_len:
                    return {
                        "status": "NARROWING",
                        "is_breaking": True,
                        "is_data_loss": True,
                        "reason": f"Length narrowed from {old_len} to {new_len}; existing values exceeding {new_len} chars risk truncation or migration failure.",
                    }
                if new_len > old_len:
                    return {
                        "status": "WIDENING",
                        "is_breaking": False,
                        "is_data_loss": False,
                        "reason": f"Length widened safely from {old_len} to {new_len}.",
                    }

            old_prec = old_col.get("precision")
            new_prec = new_col.get("precision")
            old_scale = old_col.get("scale")
            new_scale = new_col.get("scale")
            if old_prec is not None and new_prec is not None:
                if new_prec < old_prec or (old_scale is not None and new_scale is not None and new_scale < old_scale):
                    return {
                        "status": "NARROWING",
                        "is_breaking": True,
                        "is_data_loss": True,
                        "reason": f"Numeric precision/scale narrowed ({old_col.get('raw_type')} -> {new_col.get('raw_type')}); stored numbers may overflow or lose fractional precision.",
                    }
                if new_prec > old_prec or (old_scale is not None and new_scale is not None and new_scale > old_scale):
                    return {
                        "status": "WIDENING",
                        "is_breaking": False,
                        "is_data_loss": False,
                        "reason": f"Numeric precision/scale widened from {old_col.get('raw_type')} to {new_col.get('raw_type')}.",
                    }

            old_bits = old_col.get("bit_width")
            new_bits = new_col.get("bit_width")
            if old_bits is not None and new_bits is not None:
                if new_bits < old_bits:
                    return {
                        "status": "NARROWING",
                        "is_breaking": True,
                        "is_data_loss": True,
                        "reason": f"Integer width narrowed from {old_bits}-bit to {new_bits}-bit; large IDs/values may overflow.",
                    }
                if new_bits > old_bits:
                    return {
                        "status": "WIDENING",
                        "is_breaking": False,
                        "is_data_loss": False,
                        "reason": f"Integer width widened from {old_bits}-bit to {new_bits}-bit.",
                    }

            return {
                "status": "EQUIVALENT",
                "is_breaking": False,
                "is_data_loss": False,
                "reason": f"Dialect-equivalent type adjustment ({old_col.get('raw_type')} -> {new_col.get('raw_type')}).",
            }

        # Cross-family conversion
        if (old_base, new_base) in SAFE_TYPE_COERCIONS:
            return {
                "status": "COERCIBLE_TYPE_CHANGE",
                "is_breaking": True,
                "is_data_loss": False,
                "reason": f"Type family changed from {old_base} ({old_col.get('raw_type')}) to {new_base} ({new_col.get('raw_type')}); application parsers and joins may break even if existing values coerce.",
            }

        return {
            "status": "INCOMPATIBLE",
            "is_breaking": True,
            "is_data_loss": True,
            "reason": f"Incompatible type change from {old_col.get('raw_type')} ({old_base}) to {new_col.get('raw_type')} ({new_base}); conversion may fail or corrupt/lose data.",
        }
