import pytest
from core.record import PredictionRecord


def test_save_read_and_filters(service, repository, plan):
    record = service.run(plan, save=True)
    assert record.stored_id > 0
    row = repository.get(record.stored_id)
    assert row["food_type"] == "Rice"
    assert row["actual_waste_kg"] is None
    filtered = repository.list_records(start_date=plan["service_date"], food_type="Rice")
    assert len(filtered) == 1
    assert repository.list_records(food_type="Bread").empty


def test_one_prediction_per_date_food_meal_and_protect_actual(service, repository, plan):
    first = service.run(plan, save=True)
    plan["food_prepared_kg"] = 30.0
    updated = service.run(plan, save=True)
    assert updated.stored_id == first.stored_id
    repository.record_actual(first.stored_id, 1.2)
    plan["food_prepared_kg"] = 40.0
    with pytest.raises(ValueError, match="cannot be overwritten"):
        service.run(plan, save=True)
    row = repository.get(first.stored_id)
    assert row["planned_kg"] == 30.0
    assert row["actual_waste_kg"] == 1.2
    assert len(repository.list_records()) == 1


def test_actual_validation_and_history(service, repository, plan):
    outcome = service.run(plan, save=True)
    with pytest.raises(ValueError):
        repository.record_actual(outcome.stored_id, -0.1)
    with pytest.raises(ValueError):
        repository.record_actual(outcome.stored_id, 999)
    repository.record_actual(outcome.stored_id, 1.6)
    assert repository.lookup_actual(plan["service_date"], "Rice", "Lunch") == 1.6
    assert repository.lookup_actual(plan["service_date"], "Rice", "Dinner") is None


def test_delete(service, repository, plan):
    p = service.run(plan, save=True)
    assert repository.delete(p.stored_id)
    assert repository.get(p.stored_id) is None


def test_empty_table_columns(repository):
    data = repository.list_records()
    assert data.empty
    assert "predicted_waste_kg" in data.columns
