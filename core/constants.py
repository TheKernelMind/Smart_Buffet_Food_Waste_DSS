"""Shared contract matching the feature order in the saved SVR pipeline."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "models" / "svr_pipeline.joblib"
REFERENCE_CSV = ROOT / "data" / "simulated_training_reference.csv"
RESULTS_CSV = ROOT / "data" / "model_comparison.csv"
DB_PATH = ROOT / "data" / "prediction_history.sqlite3"

FEATURE_COLUMNS = [
    "type_of_food", "price", "day_of_week", "is_weekend", "season",
    "ramadan_flag", "holiday_flag", "temperature", "promotion_flag",
    "last_week_waste", "last_year_same_day_waste", "customer_count",
    "food_prepared_kg", "meal_type", "year", "month", "day_of_month",
]

MEALS = ("Breakfast", "Lunch", "Dinner")
PRICE_LEVELS = ("Low", "Moderate", "High")

# The model was trained on a simulated dataset. These are provisional rules.
MAINTAIN_BELOW_PERCENT = 10.0
REVIEW_THROUGH_PERCENT = 15.0


def season_for_month(month: int) -> str:
    """Match the dataset's northern-hemisphere month/season encoding."""
    if month in (12, 1, 2):
        return "Winter"
    if month in (3, 4, 5):
        return "Spring"
    if month in (6, 7, 8):
        return "Summer"
    if month in (9, 10, 11):
        return "Autumn"
    raise ValueError("Invalid month.")
