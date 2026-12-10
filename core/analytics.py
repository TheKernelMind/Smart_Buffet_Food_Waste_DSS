"""Compute operational summaries from stored records, without inventing actual waste."""
import pandas as pd
from .repository import PredictionRepository


class AnalyticsService:
    def __init__(self, repository: PredictionRepository):
        self.repository = repository

    def records(self, start_date=None, end_date=None, food_type=None, meal_type=None):
        return self.repository.list_records(start_date, end_date, food_type, meal_type)

    @staticmethod
    def summary(records: pd.DataFrame) -> dict:
        if records.empty:
            return dict(records=0, planned_kg=0., predicted_kg=0., waste_rate_pct=0.,
                        high_risk=0, measured_records=0, matched_prediction_kg=0.,
                        measured_waste_kg=0.)
        df = records.copy()
        measured = df[df["actual_waste_kg"].notna()]
        prepared = float(df["planned_kg"].sum())
        predicted = float(df["predicted_waste_kg"].sum())
        return {
            "records": len(df),
            "planned_kg": prepared,
            "predicted_kg": predicted,
            "waste_rate_pct": 100 * predicted / prepared if prepared else 0.,
            "high_risk": int((df["recommendation_status"] == "Consider reducing").sum()),
            "measured_records": len(measured),
            "matched_prediction_kg": float(measured["predicted_waste_kg"].sum()),
            "measured_waste_kg": float(measured["actual_waste_kg"].sum()),
        }

    @staticmethod
    def daily(records: pd.DataFrame) -> pd.DataFrame:
        if records.empty:
            return pd.DataFrame(columns=["service_date", "planned_kg", "predicted_waste_kg", "waste_rate_pct", "count"])
        result = (records.groupby("service_date", as_index=False)
                  .agg(planned_kg=("planned_kg", "sum"),
                       predicted_waste_kg=("predicted_waste_kg", "sum"),
                       count=("id", "size")))
        result["waste_rate_pct"] = 100 * result["predicted_waste_kg"] / result["planned_kg"]
        return result.sort_values("service_date")

    @staticmethod
    def by_food(records: pd.DataFrame) -> pd.DataFrame:
        if records.empty:
            return pd.DataFrame(columns=["food_type", "planned_kg", "predicted_waste_kg", "waste_rate_pct"])
        result = (records.groupby("food_type", as_index=False)
                  .agg(planned_kg=("planned_kg", "sum"),
                       predicted_waste_kg=("predicted_waste_kg", "sum")))
        result["waste_rate_pct"] = 100 * result["predicted_waste_kg"] / result["planned_kg"]
        return result.sort_values("predicted_waste_kg", ascending=False)

    @staticmethod
    def periodic(records: pd.DataFrame, period: str = "W") -> pd.DataFrame:
        if period not in ("W", "M"):
            raise ValueError("Period must be W or M.")
        if records.empty:
            return pd.DataFrame(columns=["period", "predicted_waste_kg", "planned_kg"])
        frame = records.copy()
        frame["period"] = pd.to_datetime(frame["service_date"]).dt.to_period(period).astype(str)
        return frame.groupby("period", as_index=False)[["predicted_waste_kg", "planned_kg"]].sum().sort_values("period")
