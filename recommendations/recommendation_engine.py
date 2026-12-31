"""RecommendationEngine combining schema, migration, data-safety, and compatibility advice."""
from __future__ import annotations

from typing import Any

from recommendations.compatibility_recommendations import CompatibilityRecommendations
from recommendations.data_safety_recommendations import DataSafetyRecommendations
from recommendations.migration_recommendations import MigrationRecommendations
from recommendations.schema_recommendations import SchemaRecommendations


class RecommendationEngine:
    """Produces prioritized, human-actionable recommendations for safer database changes."""

    def __init__(self) -> None:
        self.schema_recs = SchemaRecommendations()
        self.migration_recs = MigrationRecommendations()
        self.data_safety_recs = DataSafetyRecommendations()
        self.compatibility_recs = CompatibilityRecommendations()

    def generate(
        self,
        diff_result: dict[str, Any],
        breaking_changes: list[dict[str, Any]],
        data_loss_risks: list[dict[str, Any]],
        dependency_impacts: list[dict[str, Any]],
        compatibility: dict[str, Any],
        dialect: str = "postgres",
    ) -> list[dict[str, Any]]:
        """Assemble and rank prioritized remediation recommendations."""
        combined: list[dict[str, Any]] = []
        combined.extend(self.data_safety_recs.suggest(data_loss_risks))
        combined.extend(self.schema_recs.suggest(diff_result, dependency_impacts))
        combined.extend(self.migration_recs.suggest(diff_result, dialect=dialect))
        combined.extend(self.compatibility_recs.suggest(diff_result, compatibility))

        if not combined:
            combined.append(
                {
                    "category": "GENERAL",
                    "priority": "LOW",
                    "table_name": "*",
                    "title": "Schema transition looks low-risk",
                    "recommendation": (
                        "Verify the generated migration script in a staging database seeded with realistic row volumes "
                        "and confirm lock times remain within your deployment SLO."
                    ),
                    "pattern": "Standard Staging Verification",
                }
            )

        priority_rank = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
        seen: set[tuple[str, str]] = set()
        deduped: list[dict[str, Any]] = []
        for rec in sorted(combined, key=lambda r: priority_rank.get(r["priority"], 4)):
            key = (rec["table_name"], rec["title"])
            if key not in seen:
                seen.add(key)
                deduped.append(rec)
        return deduped
