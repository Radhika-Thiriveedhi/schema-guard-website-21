"""Formats a structured text/Markdown migration runbook summary."""
from __future__ import annotations

from typing import Any


class MigrationReporter:
    """Generates plain-text/Markdown operational migration summaries."""

    def render_markdown_runbook(
        self,
        comparison: dict[str, Any],
        preview: dict[str, Any],
        risk_result: dict[str, Any],
    ) -> str:
        """Build a developer-friendly Markdown runbook for PR descriptions or release tickets."""
        lines = [
            f"# Migration Review: {comparison.get('comparison_title', 'Schema Comparison')}",
            f"- **Dialect**: `{preview.get('dialect', 'postgres').upper()}`",
            f"- **Risk Score**: `{risk_result.get('risk_score', 0)}/100` (`{risk_result.get('risk_level', 'LOW')}`)",
            f"- **Rollback Feasibility**: `{preview.get('rollback_analysis', {}).get('feasibility', 'REVERSIBLE')}`",
            "",
            "## Proposed Forward DDL",
            "```sql",
            preview.get("forward_sql", "").strip(),
            "```",
            "",
            "## Proposed Rollback DDL",
            "```sql",
            preview.get("rollback_sql", "").strip(),
            "```",
        ]
        return "\n".join(lines)
