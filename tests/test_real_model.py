"""Smoke tests against the actual user-supplied SVR pipeline."""
import math
import warnings
import pandas as pd
from core.constants import MODEL_PATH, FEATURE_COLUMNS
from core.predictor import FoodWastePredictor


def test_real_model_accepts_exact_feature_contract(builder, plan, validator):
    model = FoodWastePredictor(MODEL_PATH)
    clean = validator.validate(plan)
    frame, _ = builder.build(clean)
    assert frame.columns.tolist() == FEATURE_COLUMNS
    estimate = model.predict(frame, clean["food_prepared_kg"])
    direct = float(model.pipeline.predict(frame)[0])
    assert estimate.raw_prediction_kg == direct
    assert math.isfinite(estimate.displayed_prediction_kg)
    assert 0 <= estimate.displayed_prediction_kg <= clean["food_prepared_kg"]


def test_real_model_handles_missing_history(builder, plan):
    model = FoodWastePredictor(MODEL_PATH)
    feature_row, _ = builder.build(plan, use_simulated_reference=False)
    assert pd.isna(feature_row.loc[0, "last_week_waste"])
    result = model.predict(feature_row, 20)
    assert math.isfinite(result.raw_prediction_kg)


def test_capping_logic_for_out_of_bounds(builder, plan, monkeypatch):
    model = FoodWastePredictor(MODEL_PATH)
    frame, _ = builder.build(plan)
    for raw, expected in [(-2., 0.), (25., 20.)]:
        monkeypatch.setattr(model.pipeline, "predict", lambda features: [raw])
        estimate = model.predict(frame, 20.)
        assert estimate.raw_prediction_kg == raw
        assert estimate.displayed_prediction_kg == expected
        assert estimate.correction_note


def test_real_model_service_to_report(builder, validator, repository, plan):
    from core.service import PredictionService
    from core.recommendations import RecommendationEngine
    from core.analytics import AnalyticsService
    from core.reports import ReportGenerator
    model = FoodWastePredictor(MODEL_PATH)
    service = PredictionService(validator, builder, model, RecommendationEngine(), repository)
    result = service.run(plan, save=True)
    repository.record_actual(result.stored_id, 1.25)
    analytics = AnalyticsService(repository)
    rows = analytics.records()
    assert analytics.summary(rows)["measured_records"] == 1
    assert analytics.summary(rows)["predicted_kg"] == result.record.predicted_waste_kg
    from io import BytesIO
    exported = pd.read_csv(BytesIO(ReportGenerator(analytics).csv_bytes(rows)))
    assert exported.loc[0, "Actual Waste (kg)"] == 1.25


def test_reproduce_original_test_metrics():
    import pytest
    from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
    from core.constants import REFERENCE_CSV, RESULTS_CSV
    model = FoodWastePredictor(MODEL_PATH)
    rows = pd.read_csv(REFERENCE_CSV, parse_dates=["date"]).sort_values("date").reset_index(drop=True)
    boundary = rows.loc[int(len(rows)*.66), "date"]
    test = rows[rows.date > boundary].copy()
    assert len(test) == 1696
    test["year"] = test.date.dt.year
    test["month"] = test.date.dt.month
    test["day_of_month"] = test.date.dt.day
    pred = model.pipeline.predict(test[FEATURE_COLUMNS])
    actual = test.wastage_food_amount
    metrics = pd.read_csv(RESULTS_CSV).set_index("Model").loc["Support Vector Regression"]
    assert mean_absolute_error(actual, pred) == pytest.approx(metrics["MAE (kg)"], abs=1e-7)
    assert mean_squared_error(actual, pred)**.5 == pytest.approx(metrics["RMSE (kg)"], abs=1e-7)
    assert r2_score(actual, pred) == pytest.approx(metrics["R²"], abs=1e-7)


def test_unphysical_output_requires_review(builder, validator, repository, plan, monkeypatch):
    from core.service import PredictionService
    from core.recommendations import RecommendationEngine
    model = FoodWastePredictor(MODEL_PATH)
    monkeypatch.setattr(model.pipeline, 'predict', lambda features: [-2.0])
    result = PredictionService(validator, builder, model, RecommendationEngine(), repository).run(plan)
    assert result.record.predicted_waste_kg == 0
    assert result.record.raw_prediction_kg == -2
    assert result.record.recommendation_status == 'Review'
