"""Fixtures for deterministic unit tests that do not depend on the installed UI."""
from datetime import date
import pytest
from core.repository import PredictionRepository
from core.features import FeatureBuilder
from core.validator import InputValidator
from core.recommendations import RecommendationEngine
from core.service import PredictionService
from core.constants import REFERENCE_CSV


@pytest.fixture
def repository(tmp_path):
    return PredictionRepository(tmp_path / "test.sqlite3")


@pytest.fixture
def builder(repository):
    return FeatureBuilder(repository, REFERENCE_CSV)


@pytest.fixture
def plan():
    return dict(service_date=date(2025, 5, 20), food_type="Rice", meal_type="Lunch",
                price="Moderate", food_prepared_kg=20.0, estimated_customers=120,
                temperature=34.5, ramadan_flag=0, holiday_flag=0, promotion_flag=0)


@pytest.fixture
def validator(builder):
    return InputValidator(builder.valid_foods)


class DummyPredictor:
    """Deterministic model stub for isolation; real model is smoke-tested separately."""
    def __init__(self, value=2.0):
        self.value = value

    def predict(self, features, prepared_kg):
        from core.predictor import WasteEstimate
        return WasteEstimate(self.value, self.value)


@pytest.fixture
def service(validator, builder, repository):
    return PredictionService(validator, builder, DummyPredictor(), RecommendationEngine(), repository)
