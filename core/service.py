"""Orchestration layer matching the Phase 2 UML's PredictionService."""
from dataclasses import dataclass
from .validator import InputValidator
from .features import FeatureBuilder
from .predictor import FoodWastePredictor, WasteEstimate
from .recommendations import RecommendationEngine, Recommendation
from .repository import PredictionRepository
from .record import PredictionRecord


@dataclass
class PredictionOutcome:
    record: PredictionRecord
    estimate: WasteEstimate
    recommendation: Recommendation
    model_features: object
    stored_id: int | None = None


class PredictionService:
    def __init__(self, validator: InputValidator, feature_builder: FeatureBuilder,
                 predictor: FoodWastePredictor, recommendation_engine: RecommendationEngine,
                 repository: PredictionRepository):
        self.validator = validator
        self.feature_builder = feature_builder
        self.predictor = predictor
        self.recommendation_engine = recommendation_engine
        self.repository = repository

    def run(self, raw_input: dict, use_simulated_reference=False, save=False) -> PredictionOutcome:
        plan = self.validator.validate(raw_input)
        features, meta = self.feature_builder.build(plan, use_simulated_reference)
        estimate = self.predictor.predict(features, plan["food_prepared_kg"])
        suggestion = self.recommendation_engine.evaluate(
            estimate.displayed_prediction_kg, plan["food_prepared_kg"]
        )
        if estimate.correction_note:
            suggestion = Recommendation(suggestion.rate_pct, "Review", "Review model output and demand manually; the raw estimate was outside physical limits.")
        record = PredictionRecord(
            service_date=plan["service_date"].isoformat(),
            food_type=plan["food_type"],
            meal_type=plan["meal_type"],
            price=plan["price"],
            planned_kg=plan["food_prepared_kg"],
            estimated_customers=plan["estimated_customers"],
            temperature=plan["temperature"],
            ramadan_flag=plan["ramadan_flag"],
            holiday_flag=plan["holiday_flag"],
            promotion_flag=plan["promotion_flag"],
            predicted_waste_kg=estimate.displayed_prediction_kg,
            raw_prediction_kg=estimate.raw_prediction_kg,
            waste_rate_pct=suggestion.rate_pct,
            recommendation_status=suggestion.status,
            recommendation=suggestion.message,
            last_week_waste=meta["last_week_waste"],
            last_week_source=meta["last_week_source"],
            last_year_same_day_waste=meta["last_year_same_day_waste"],
            last_year_source=meta["last_year_source"],
            correction_note=estimate.correction_note,
        )
        stored_id = self.repository.save(record) if save else None
        return PredictionOutcome(record, estimate, suggestion, features, stored_id)
