import pytest
from core.recommendations import RecommendationEngine


@pytest.mark.parametrize("waste, expected", [
    (0.0, "Maintain"), (9.99, "Maintain"),
    (10.0, "Review"), (15.0, "Review"), (15.01, "Consider reducing")
])
def test_threshold_boundaries(waste, expected):
    rec = RecommendationEngine().evaluate(waste, 100)
    assert rec.status == expected
    assert rec.rate_pct == pytest.approx(waste)


def test_invalid_quantity():
    engine = RecommendationEngine()
    with pytest.raises(ValueError):
        engine.evaluate(2, 0)
    with pytest.raises(ValueError):
        engine.evaluate(21, 20)
