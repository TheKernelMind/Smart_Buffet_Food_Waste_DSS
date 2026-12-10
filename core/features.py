"""Assemble exact 17-feature inference inputs, with auditable historical provenance."""
from datetime import timedelta
from pathlib import Path
import pandas as pd
from .constants import FEATURE_COLUMNS, season_for_month
from .repository import PredictionRepository


class FeatureBuilder:
    def __init__(self, repository: PredictionRepository, reference_csv: str | Path | None = None):
        self.repository = repository
        self.simulated_history = None
        self.valid_foods = []
        self.default_prices = {}
        if reference_csv and Path(reference_csv).exists():
            data = pd.read_csv(reference_csv, parse_dates=["date"])
            self.valid_foods = sorted(data["type_of_food"].dropna().unique().tolist())
            self.default_prices = {food: values.mode().iloc[0]
                                   for food, values in data.groupby("type_of_food")["price"]
                                   if not values.dropna().empty}
            # Reference is simulated and must be explicitly opted into for demo use.
            self.simulated_history = data

    def default_price(self, food_type):
        """Most frequent price category for a food in the reference dataset."""
        return self.default_prices.get(food_type, "Moderate")

    def _history_value(self, target_date, food_type, meal_type, use_simulated: bool):
        # Prevent future-data leakage: callers only pass past service dates.
        measured = self.repository.lookup_actual(target_date, food_type, meal_type)
        if measured is not None:
            return measured, "Measured record"
        if use_simulated and self.simulated_history is not None:
            frame = self.simulated_history
            matches = frame.loc[
                (frame["date"] == pd.Timestamp(target_date))
                & (frame["type_of_food"] == food_type)
                & (frame["meal_type"] == meal_type),
                "wastage_food_amount",
            ].dropna()
            if not matches.empty:
                return float(matches.iloc[0]), "Simulated demo record"
        return None, "Missing: training-median imputation"

    def build(self, plan: dict, use_simulated_reference: bool = False):
        service_date = plan["service_date"]
        last_week_date = service_date - timedelta(days=7)
        same_day_last_year = (pd.Timestamp(service_date) - pd.DateOffset(years=1)).date()
        # The reference dates are strictly prior to the requested service date.
        assert last_week_date < service_date and same_day_last_year < service_date
        week_value, week_source = self._history_value(
            last_week_date, plan["food_type"], plan["meal_type"], use_simulated_reference
        )
        year_value, year_source = self._history_value(
            same_day_last_year, plan["food_type"], plan["meal_type"], use_simulated_reference
        )
        values = {
            "type_of_food": plan["food_type"],
            "price": plan["price"],
            "day_of_week": service_date.strftime("%A"),
            "is_weekend": int(service_date.weekday() >= 5),  # Sat/Sun matches training CSV
            "season": season_for_month(service_date.month),
            "ramadan_flag": plan["ramadan_flag"],
            "holiday_flag": plan["holiday_flag"],
            "temperature": plan["temperature"],
            "promotion_flag": plan["promotion_flag"],
            "last_week_waste": week_value if week_value is not None else float("nan"),
            "last_year_same_day_waste": year_value if year_value is not None else float("nan"),
            "customer_count": plan["estimated_customers"],
            "food_prepared_kg": plan["food_prepared_kg"],
            "meal_type": plan["meal_type"],
            "year": service_date.year,
            "month": service_date.month,
            "day_of_month": service_date.day,
        }
        meta = {
            "last_week_waste": week_value,
            "last_week_source": week_source,
            "last_year_same_day_waste": year_value,
            "last_year_source": year_source,
            "last_week_date": str(last_week_date),
            "last_year_date": str(same_day_last_year),
        }
        return pd.DataFrame([[values[name] for name in FEATURE_COLUMNS]], columns=FEATURE_COLUMNS), meta
