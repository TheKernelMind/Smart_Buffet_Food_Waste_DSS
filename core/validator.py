"""Validate planned buffet input before passing it to the model."""
from datetime import date, datetime
import math
from .constants import MEALS, PRICE_LEVELS


class InputValidator:
    def __init__(self, valid_foods):
        self.valid_foods = set(valid_foods)

    def validate(self, raw: dict) -> dict:
        required = ("service_date", "food_type", "meal_type", "price",
                    "food_prepared_kg", "estimated_customers", "temperature",
                    "ramadan_flag", "holiday_flag", "promotion_flag")
        missing = [field for field in required if field not in raw or raw[field] is None]
        if missing:
            raise ValueError("Missing required field(s): " + ", ".join(missing))
        clean = dict(raw)
        if isinstance(raw["service_date"], str):
            try:
                clean["service_date"] = date.fromisoformat(raw["service_date"])
            except ValueError as exc:
                raise ValueError("Use a valid service date (YYYY-MM-DD).") from exc
        elif isinstance(raw["service_date"], datetime):
            clean["service_date"] = raw["service_date"].date()
        elif not isinstance(raw["service_date"], date):
            raise ValueError("Service date must be a date.")
        if raw["food_type"] not in self.valid_foods:
            raise ValueError("Select a supported food type.")
        if raw["meal_type"] not in MEALS:
            raise ValueError("Select Breakfast, Lunch, or Dinner.")
        if raw["price"] not in PRICE_LEVELS:
            raise ValueError("Price category must be Low, Moderate or High.")
        try:
            clean["food_prepared_kg"] = float(raw["food_prepared_kg"])
            clean["estimated_customers"] = int(raw["estimated_customers"])
            clean["temperature"] = float(raw["temperature"])
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("Enter numeric preparation quantity, customers and temperature.") from exc
        if not (math.isfinite(clean["food_prepared_kg"]) and clean["food_prepared_kg"] > 0):
            raise ValueError("Planned food quantity must be greater than zero kg.")
        if not 1 <= clean["estimated_customers"] <= 100000:
            raise ValueError("Estimated customer count must be between 1 and 100,000.")
        if isinstance(raw["estimated_customers"], float) and not raw["estimated_customers"].is_integer():
            raise ValueError("Customer count must be a whole number.")
        if not (math.isfinite(clean["temperature"]) and -30 <= clean["temperature"] <= 65):
            raise ValueError("Temperature must be between -30 and 65 °C.")
        for flag in ("ramadan_flag", "holiday_flag", "promotion_flag"):
            if clean[flag] not in (0, 1, False, True):
                raise ValueError(f"{flag} must be 0 or 1.")
            clean[flag] = int(clean[flag])
        return clean
