"""Tests for RiskRecommendationEngine, RiskScorer, and RiskClassifier."""
from pathlib import Path
from comparator.comparison_engine import ComparisonEngine
from parser.parser_factory import ParserFactory
from risk_engine.risk_recommendation_engine import RiskRecommendationEngine


def test_ecommerce_v1_to_v2_scores_high_or_critical():
    base_dir = Path(__file__).resolve().parent.parent / "sample_data"
    v1_sql = (base_dir / "version_1" / "ecommerce.sql").read_text(encoding="utf-8")
    v2_sql = (base_dir / "version_2" / "ecommerce.sql").read_text(encoding="utf-8")

    factory = ParserFactory()
    n1 = factory.parse_and_normalize(v1_sql, "sql", "postgres")
    n2 = factory.parse_and_normalize(v2_sql, "sql", "postgres")
    diff = ComparisonEngine().run_comparison(n1, n2)
    eval_res = RiskRecommendationEngine().evaluate(n1, n2, diff, dialect="postgres")

    assert eval_res["risk_score"] >= 45
    assert eval_res["risk_level"] in ("HIGH", "CRITICAL")
    assert len(eval_res["checklist"]) == 5
    assert len(eval_res["recommendations"]) >= 3
