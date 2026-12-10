"""Domain entity for one planned food type/meal/service-date prediction."""
from dataclasses import dataclass


@dataclass
class PredictionRecord:
    service_date: str
    food_type: str
    meal_type: str
    price: str
    planned_kg: float
    estimated_customers: int
    temperature: float
    ramadan_flag: int
    holiday_flag: int
    promotion_flag: int
    predicted_waste_kg: float
    raw_prediction_kg: float
    waste_rate_pct: float
    recommendation_status: str
    recommendation: str
    last_week_waste: float | None
    last_week_source: str
    last_year_same_day_waste: float | None
    last_year_source: str
    correction_note: str | None = None
