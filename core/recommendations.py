"""Transparent rule-based recommendations. Does NOT optimize production quantities."""
from dataclasses import dataclass
import math
from .constants import MAINTAIN_BELOW_PERCENT, REVIEW_THROUGH_PERCENT


@dataclass(frozen=True)
class Recommendation:
    rate_pct: float
    status: str
    message: str


class RecommendationEngine:
    def evaluate(self, predicted_kg: float, prepared_kg: float) -> Recommendation:
        if not math.isfinite(prepared_kg) or prepared_kg <= 0:
            raise ValueError("Prepared amount must be positive.")
        if not math.isfinite(predicted_kg) or predicted_kg < 0 or predicted_kg > prepared_kg:
            raise ValueError("Prediction outside physical limits. Validate it first.")
        rate = 100 * predicted_kg / prepared_kg
        if rate < MAINTAIN_BELOW_PERCENT:
            return Recommendation(rate, "Maintain", "Maintain the planned preparation quantity.")
        if rate <= REVIEW_THROUGH_PERCENT:
            return Recommendation(rate, "Review", "Review the planned quantity and demand estimate.")
        return Recommendation(rate, "Consider reducing", "Consider reducing preparation after checking expected demand and service needs.")


    def compare(self, previous, current):
        """Compare only quantity changes with identical remaining model inputs.

        Keep the percentage-based classification, but add independent guidance
        on the absolute change in waste. Never infer demand or shortage risk.
        """
        if previous is None or previous.record.planned_kg == current.record.planned_kg:
            return None
        if previous.record.correction_note or current.record.correction_note:
            return None
        before = previous.model_features.drop(columns=["food_prepared_kg"])
        after = current.model_features.drop(columns=["food_prepared_kg"])
        if not before.equals(after):
            return None
        old, new = previous.record, current.record
        delta = new.predicted_waste_kg - old.predicted_waste_kg
        if round(delta, 2) < 0:
            message = f"Estimated waste decreases by {abs(delta):.2f} kg."
        elif round(delta, 2) > 0:
            message = f"Estimated waste increases by {delta:.2f} kg."
        else:
            message = "Estimated waste is approximately unchanged."
        # A lower waste amount does not necessarily mean lower relative waste.
        if new.waste_rate_pct > old.waste_rate_pct and delta < 0:
            message += " Less waste by weight does not automatically change the preparation advice."
        warning = None
        if new.planned_kg < old.planned_kg:
            warning = ("Before reducing preparation, check that the revised quantity can meet expected customer demand. "
                       "This system cannot determine whether enough food will be available.")
        return PreparationComparison(old.planned_kg, old.predicted_waste_kg,
                                     new.planned_kg, new.predicted_waste_kg, message, warning)


@dataclass(frozen=True)
class PreparationComparison:
    previous_prepared_kg: float
    previous_waste_kg: float
    current_prepared_kg: float
    current_waste_kg: float
    message: str
    demand_warning: str | None

    @property
    def waste_change_kg(self):
        return self.current_waste_kg - self.previous_waste_kg
