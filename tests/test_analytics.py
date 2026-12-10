import pytest
from datetime import timedelta
from core.analytics import AnalyticsService
from core.reports import ReportGenerator


def test_totals_reports_and_actual_subset(service, repository, plan):
    first = service.run(plan, save=True)
    plan2 = dict(plan)
    plan2["food_type"] = "Chicken"
    second = service.run(plan2, save=True)
    repository.record_actual(first.stored_id, 1.1)
    analytics = AnalyticsService(repository)
    df = analytics.records()
    summary = analytics.summary(df)
    assert summary["records"] == 2
    assert summary["predicted_kg"] == pytest.approx(4.)
    assert summary["planned_kg"] == pytest.approx(40.)
    assert summary["waste_rate_pct"] == pytest.approx(10.)
    assert summary["matched_prediction_kg"] == pytest.approx(2.)
    assert summary["measured_waste_kg"] == pytest.approx(1.1)
    assert len(analytics.by_food(df)) == 2
    assert len(analytics.daily(df)) == 1
    report = ReportGenerator(analytics)
    from io import BytesIO
    import pandas as pd
    exported = pd.read_csv(BytesIO(report.csv_bytes(df)))
    assert "Rice" in exported["Food Type"].tolist()
    assert "Actual Waste (kg)" in exported
    assert "correction_note" not in exported
    assert "waste_rate_pct" not in exported
    assert not any("_" in col for col in exported.columns)
    assert not hasattr(report, "make_summary")


def test_two_days_of_aggregation(service, repository, plan):
    service.run(plan, save=True)
    later = dict(plan)
    later["service_date"] += timedelta(days=1)
    service.run(later, save=True)
    analytics = AnalyticsService(repository)
    df = analytics.records()
    assert len(analytics.daily(df)) == 2
    assert len(analytics.periodic(df, "M")) == 1
    with pytest.raises(ValueError):
        analytics.periodic(df, "Y")
