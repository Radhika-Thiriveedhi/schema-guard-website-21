"""Coordinates risk detectors, scoring, classification, and recommendations."""
from __future__ import annotations

from typing import Any

from recommendations.recommendation_engine import RecommendationEngine
from risk_engine.breaking_change_detector import BreakingChangeDetector
from risk_engine.compatibility_checker import CompatibilityChecker
from risk_engine.data_loss_detector import DataLossDetector
from risk_engine.dependency_impact_detector import DependencyImpactDetector
from risk_engine.migration_validator import MigrationValidator
from risk_engine.risk_classifier import RiskClassifier
from risk_engine.risk_scorer import RiskScorer


class RiskRecommendationEngine:
    """End-to-end risk assessment and mitigation pipeline for schema comparisons."""

    def __init__(self) -> None:
        self.breaking_detector = BreakingChangeDetector()
        self.data_loss_detector = DataLossDetector()
        self.dependency_detector = DependencyImpactDetector()
        self.compatibility_checker = CompatibilityChecker()
        self.scorer = RiskScorer()
        self.classifier = RiskClassifier()
        self.validator = MigrationValidator()
        self.recommendation_engine = RecommendationEngine()

    def evaluate(
        self,
        base_schema: dict[str, Any],
        target_schema: dict[str, Any],
        diff_result: dict[str, Any],
        dialect: str = "postgres",
    ) -> dict[str, Any]:
        """Run all risk detectors, compute risk score/level, checklist, and recommendations."""
        breaking_changes = self.breaking_detector.detect(diff_result)
        data_loss_risks = self.data_loss_detector.detect(diff_result)
        dependency_impacts = self.dependency_detector.detect(base_schema, target_schema, diff_result)
        compatibility = self.compatibility_checker.check(diff_result, dialect=dialect)

        score_info = self.scorer.score(
            diff_result,
            breaking_changes,
            data_loss_risks,
            dependency_impacts,
            compatibility,
        )
        classification = self.classifier.classify(
            score_info["score"],
            breaking_changes,
            data_loss_risks,
            dependency_impacts,
        )
        checklist = self.validator.build_safety_checklist(
            diff_result,
            data_loss_risks,
            dependency_impacts,
            compatibility,
        )
        recommendations = self.recommendation_engine.generate(
            diff_result=diff_result,
            breaking_changes=breaking_changes,
            data_loss_risks=data_loss_risks,
            dependency_impacts=dependency_impacts,
            compatibility=compatibility,
            dialect=dialect,
        )

        return {
            "risk_score": score_info["score"],
            "score_breakdown": score_info["breakdown"],
            "risk_level": classification["risk_level"],
            "badge_label": classification["badge_label"],
            "summary": classification["summary"],
            "disclaimer": classification["disclaimer"],
            "breaking_changes": breaking_changes,
            "data_loss_risks": data_loss_risks,
            "dependency_impacts": dependency_impacts,
            "compatibility": compatibility,
            "checklist": checklist,
            "recommendations": recommendations,
        }
