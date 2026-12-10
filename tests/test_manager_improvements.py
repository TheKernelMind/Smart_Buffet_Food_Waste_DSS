import pytest
from core.predictor import WasteEstimate
from core.presentation import manager_frame, food_label


def test_food_defaults_match_reference(builder):
    assert builder.default_price('Beef') == 'High'
    assert builder.default_price('Rice') == 'Low'
    assert builder.default_price('Chicken') == 'Moderate'
    assert builder.default_price('Grilled_Meat') == 'High'
    assert food_label('Grilled_Meat') == 'Grilled Meat'
    assert set(builder.default_prices) == set(builder.valid_foods)


def test_lower_kg_with_higher_rate(service, plan, monkeypatch):
    monkeypatch.setattr(service.predictor, 'predict', lambda features, prepared: WasteEstimate(2.27, 2.27) if prepared == 20 else WasteEstimate(.94, .94))
    first = service.run(plan)
    second = service.run(dict(plan, food_prepared_kg=7))
    comparison = service.recommendation_engine.compare(first, second)
    assert second.record.waste_rate_pct > first.record.waste_rate_pct
    assert comparison.waste_change_kg == pytest.approx(-1.33)
    assert 'decreases by 1.33 kg' in comparison.message
    assert 'customer demand' in comparison.demand_warning
    assert second.record.recommendation_status == 'Review'
    reverse = service.recommendation_engine.compare(second, first)
    assert reverse.waste_change_kg == pytest.approx(1.33)
    assert reverse.demand_warning is None


def test_comparison_rejects_changed_inputs(service, plan):
    first = service.run(plan)
    second = service.run(dict(plan, food_prepared_kg=10, estimated_customers=130))
    assert service.recommendation_engine.compare(first, second) is None
    assert service.recommendation_engine.compare(first, first) is None
    assert service.recommendation_engine.compare(None, first) is None


def test_comparison_rejects_corrected_estimate(service, plan, monkeypatch):
    first = service.run(plan)
    monkeypatch.setattr(service.predictor, 'predict', lambda features, prepared: WasteEstimate(-1, 0, 'capped'))
    second = service.run(dict(plan, food_prepared_kg=10))
    assert service.recommendation_engine.compare(first, second) is None


def test_friendly_exports_do_not_mutate_data(service, repository, plan):
    service.run(dict(plan, food_type='Grilled_Meat'), save=True)
    original = repository.list_records()
    display = manager_frame(original)
    assert display.iloc[0]['Food Type'] == 'Grilled Meat'
    assert display.iloc[0]['Last Week Data Source'] == 'Unavailable - typical value used'
    assert original.iloc[0]['food_type'] == 'Grilled_Meat'


def test_chart_labels_and_food_names():
    import pandas as pd
    from core.presentation import build_chart
    data = pd.DataFrame({'food_type': ['Grilled_Meat'], 'predicted_waste_kg': [1.5]})
    fig = build_chart(data, kind='bar', x='food_type', y='predicted_waste_kg', title='Waste by food type')
    assert fig.layout.xaxis.title.text == 'Food Type'
    assert fig.layout.yaxis.title.text == 'Predicted Waste (kg)'
    assert list(fig.data[0].x) == ['Grilled Meat']
    assert 'predicted_waste_kg' not in fig.data[0].hovertemplate
    assert data.iloc[0]['food_type'] == 'Grilled_Meat'


def test_priority_uses_status_and_waste_weight():
    import pandas as pd
    from core.presentation import prioritize
    data = pd.DataFrame({'recommendation_status': ['Review','Consider reducing','Consider reducing','Maintain'],
                         'predicted_waste_kg': [8, 1, 4, 2]})
    assert prioritize(data).index.tolist() == [2, 1, 0, 3]
