import math
import pytest


def test_valid_plan(validator, plan):
    result = validator.validate(plan)
    assert result["estimated_customers"] == 120
    assert result["service_date"].isoformat() == "2025-05-20"


@pytest.mark.parametrize("changes", [
    {"food_prepared_kg": 0}, {"food_prepared_kg": -1},
    {"food_prepared_kg": float("nan")}, {"estimated_customers": 0},
    {"temperature": float("inf")}, {"price": "Unknown"},
    {"meal_type": "Brunch"}, {"food_type": "Nonexistent"},
    {"promotion_flag": 7}, {"service_date": "bad date"},
])
def test_invalid_inputs_rejected(validator, plan, changes):
    with pytest.raises(ValueError):
        validator.validate({**plan, **changes})


def test_missing_inputs_rejected(validator, plan):
    plan.pop("temperature")
    with pytest.raises(ValueError, match="Missing required"):
        validator.validate(plan)
