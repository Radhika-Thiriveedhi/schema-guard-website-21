"""Checks backward compatibility of target schema against legacy application queries."""
from __future__ import annotations

from typing import Any

from analyzer.compatibility_analyzer import CompatibilityAnalyzer


class CompatibilityChecker:
    """Evaluates whether old application queries and contracts remain valid on target schema."""

    def __init__(self) -> None:
        self.dialect_analyzer = CompatibilityAnalyzer()

    def check(self, diff_result: dict[str, Any], dialect: str = "postgres") -> dict[str, Any]:
        """Compute backward compatibility status, contract issues, and dialect advisories."""
        issues: list[dict[str, Any]] = []

        for dt in diff_result.get("deleted_tables", []):
            issues.append(
                {
                    "severity": "CRITICAL",
                    "table_name": dt["table_name"],
                    "contract": "Table Existence",
                    "detail": f"Queries referencing '{dt['table_name']}' will fail with undefined table errors.",
                }
            )

        for dc in diff_result.get("deleted_columns", []):
            issues.append(
                {
                    "severity": "HIGH",
                    "table_name": dc["table_name"],
                    "contract": "SELECT / INSERT / UPDATE Column Projection",
                    "detail": f"Legacy code selecting or writing '{dc['table_name']}.{dc['column_name']}' will fail.",
                }
            )

        for ac in diff_result.get("added_columns", []):
            if ac.get("unsafe_not_null"):
                issues.append(
                    {
                        "severity": "HIGH",
                        "table_name": ac["table_name"],
                        "contract": "INSERT Contract",
                        "detail": (
                            f"Old INSERT statements on '{ac['table_name']}' do not provide '{ac['column_name']}', "
                            "which is NOT NULL without a DEFAULT."
                        ),
                    }
                )

        for mc in diff_result.get("modified_columns", []):
            if mc.get("type_changed") and mc.get("type_status") not in ("WIDENING", "EQUIVALENT"):
                issues.append(
                    {
                        "severity": "HIGH",
                        "table_name": mc["table_name"],
                        "contract": "Column Type & Join Compatibility",
                        "detail": (
                            f"Column '{mc['table_name']}.{mc['column_name']}' changed from {mc['old_type']} "
                            f"to {mc['new_type']}; application deserialization or FK joins may fail."
                        ),
                    }
                )
            if mc.get("became_not_null"):
                issues.append(
                    {
                        "severity": "HIGH",
                        "table_name": mc["table_name"],
                        "contract": "NULL Write Contract",
                        "detail": f"Legacy writers inserting NULL into '{mc['table_name']}.{mc['column_name']}' will fail.",
                    }
                )

        dialect_notes = self.dialect_analyzer.analyze_dialect_constraints(dialect, diff_result)
        backward_compatible = len(issues) == 0

        if backward_compatible and not dialect_notes:
            summary = "Target schema appears backward-compatible with existing application queries."
        elif backward_compatible:
            summary = "Application contracts appear backward-compatible, though dialect-specific DDL caveats apply."
        else:
            summary = (
                f"Detected {len(issues)} backward-compatibility issue(s) that could break running "
                "application queries during rolling deployments."
            )

        return {
            "backward_compatible": backward_compatible,
            "issue_count": len(issues),
            "issues": issues,
            "dialect_notes": dialect_notes,
            "summary": summary,
        }
