from datetime import date, timedelta
import math
import pandas as pd
from core.constants import FEATURE_COLUMNS


def test_feature_order_and_date(builder, plan):
    frame, meta = builder.build(plan)
    assert frame.columns.tolist() == FEATURE_COLUMNS
    assert frame.shape == (1, 17)
    assert frame.at[0, "day_of_week"] == "Tuesday"
    assert frame.at[0, "season"] == "Spring"
    assert frame.at[0, "year"] == 2025
    assert frame.at[0, "month"] == 5
    assert frame.at[0, "day_of_month"] == 20
    assert frame.at[0, "customer_count"] == 120
    assert math.isnan(frame.at[0, "last_week_waste"])
    assert meta["last_week_source"].startswith("Missing")


def test_weekend_encoding(builder, plan):
    plan["service_date"] = date(2026, 11, 28)  # Saturday
    frame, _ = builder.build(plan)
    assert frame.at[0, "is_weekend"] == 1
    plan["service_date"] = date(2026, 11, 29)  # Sunday
    frame, _ = builder.build(plan)
    assert frame.at[0, "is_weekend"] == 1


def test_simulated_history_is_opt_in(builder, plan):
    raw = builder.simulated_history
    source = raw.iloc[400]
    plan["service_date"] = (source["date"] + pd.Timedelta(days=7)).date()
    plan["food_type"] = source["type_of_food"]
    plan["meal_type"] = source["meal_type"]
    absent, _ = builder.build(plan, use_simulated_reference=False)
    enabled, meta = builder.build(plan, use_simulated_reference=True)
    assert math.isnan(absent.at[0, "last_week_waste"])
    assert enabled.at[0, "last_week_waste"] == float(source["wastage_food_amount"])
    assert meta["last_week_source"] == "Simulated demo record"


def test_only_matching_past_actuals_used(builder, repository, plan, service):
    from core.record import PredictionRecord
    older = plan.copy()
    older["service_date"] = plan["service_date"] - timedelta(days=7)
    saved = service.run(older, save=True)
    repository.record_actual(saved.stored_id, 1.3)
    row, meta = builder.build(plan, use_simulated_reference=True)
    assert row.at[0, "last_week_waste"] == 1.3
    assert meta["last_week_source"] == "Measured record"
    # The new prediction's own date must never be read as historical input.
    assert meta["last_week_date"] < str(plan["service_date"])
    assert meta["last_year_date"] < str(plan["service_date"])


def test_last_year_actual_and_leap_date(builder, repository, plan, service):
    from datetime import date
    past = dict(plan, service_date=date(2024, 2, 28))
    record = service.run(past, save=True)
    repository.record_actual(record.stored_id, 2.3)
    current = dict(plan, service_date=date(2025, 2, 28))
    row, meta = builder.build(current)
    assert row.at[0, 'last_year_same_day_waste'] == 2.3
    assert meta['last_year_source'] == 'Measured record'
    _, leap = builder.build(dict(plan, service_date=date(2024, 2, 29)))
    assert leap['last_year_date'] == '2023-02-28'
