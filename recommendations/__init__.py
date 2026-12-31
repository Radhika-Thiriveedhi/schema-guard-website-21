"""Recommendations package."""
from recommendations.compatibility_recommendations import CompatibilityRecommendations
from recommendations.data_safety_recommendations import DataSafetyRecommendations
from recommendations.migration_recommendations import MigrationRecommendations
from recommendations.recommendation_engine import RecommendationEngine
from recommendations.schema_recommendations import SchemaRecommendations

__all__ = [
    "RecommendationEngine",
    "SchemaRecommendations",
    "MigrationRecommendations",
    "DataSafetyRecommendations",
    "CompatibilityRecommendations",
]
