"""Maps numeric risk scores and critical signals to human-readable risk tiers."""
from __future__ import annotations

from typing import Any


class RiskClassifier:
    """Classifies migration risk into LOW, MEDIUM, HIGH, or CRITICAL."""

    def classify(
        self,
        score: float,
        breaking_changes: list[dict[str, Any]],
        data_loss_risks: list[dict[str, Any]],
        dependency_impacts: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Classify overall risk tier with explicit rationale and static-analysis caveat."""
        has_critical_signal = any(
            item.get("severity") == "CRITICAL" for item in (breaking_changes + data_loss_risks + dependency_impacts)
        )

        if has_critical_signal or score >= 75:
            level = "CRITICAL"
            badge_label = "Critical Risk"
            summary = "Migration includes destructive drops or critical integrity breakages. Do not apply without expand/contract refactoring and verified backups."
        elif score >= 45 or (len(data_loss_risks) > 0 and len(breaking_changes) >= 2):
            level = "HIGH"
            badge_label = "High Risk"
            summary = "Migration contains breaking changes, data-loss potential, or referential integrity removals requiring staged rollout."
        elif score >= 20 or len(breaking_changes) > 0:
            level = "MEDIUM"
            badge_label = "Medium Risk"
            summary = "Moderate structural changes detected; validate application assumptions and staging row data prior to deployment."
        else:
            level = "LOW"
            badge_label = "Low Risk"
            summary = "Changes appear additive or non-breaking under static schema inspection."

        return {
            "risk_level": level,
            "badge_label": badge_label,
            "summary": summary,
            "disclaimer": (
                "Illustrative static analysis findings. Actual production impact depends on existing data, "
                "application queries, database engine version, and table lock behavior."
            ),
        }
