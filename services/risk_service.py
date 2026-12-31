"""Service for risk analysis retrieval and checklist persistence."""
from __future__ import annotations

from typing import Any, Optional

from models.comparison_model import ComparisonModel
from models.risk_model import RiskModel


class RiskService:
    """Fetches risk assessments, compatibility findings, and recommendations."""

    @staticmethod
    def get_risk_bundle(comparison_id: int) -> Optional[dict[str, Any]]:
        """Return comparison + risk findings + diff summary."""
        comp = ComparisonModel.get_by_id(comparison_id)
        if not comp:
            return None
        risk = RiskModel.get_by_comparison(comparison_id)
        return {
            "comparison": comp,
            "diff": comp.get("diff_summary", {}),
            "risk": risk,
        }

    @staticmethod
    def list_recent_risk_comparisons() -> list[dict[str, Any]]:
        """Return comparisons sorted with highest risk visible for triage."""
        return ComparisonModel.list_all()
