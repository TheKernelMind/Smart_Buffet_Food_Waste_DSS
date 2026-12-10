"""Inference wrapper for the pre-trained scikit-learn Pipeline."""
from dataclasses import dataclass
from pathlib import Path
import math
import warnings
import joblib
import pandas as pd
from .constants import FEATURE_COLUMNS


@dataclass(frozen=True)
class WasteEstimate:
    raw_prediction_kg: float
    displayed_prediction_kg: float
    correction_note: str | None = None


class FoodWastePredictor:
    def __init__(self, model_path):
        model_path = Path(model_path)
        if not model_path.exists():
            raise FileNotFoundError(f"SVR pipeline not found: {model_path}")
        # Only load trusted model files. joblib/pickle deserialization executes code.
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            self.__pipeline = joblib.load(model_path)
        self.version_warnings = [str(item.message) for item in caught if "version" in str(item.message).lower()]
        actual = list(getattr(self.__pipeline, "feature_names_in_", []))
        if actual != FEATURE_COLUMNS:
            raise RuntimeError(f"Unexpected model input columns: {actual}. Expected {FEATURE_COLUMNS}.")
        if not hasattr(self.__pipeline, "predict"):
            raise TypeError("The model file is not a fitted inference pipeline.")

    @property
    def pipeline(self):
        return self.__pipeline

    def predict(self, feature_row: pd.DataFrame, prepared_kg: float) -> WasteEstimate:
        if prepared_kg <= 0 or not math.isfinite(prepared_kg):
            raise ValueError("Prepared quantity must be a positive finite number.")
        if list(feature_row.columns) != FEATURE_COLUMNS or len(feature_row) != 1:
            raise ValueError("Model input must be one record with all 17 features in the correct order.")
        raw = float(self.__pipeline.predict(feature_row)[0])
        if not math.isfinite(raw):
            raise ValueError("The model returned a non-finite prediction.")
        if raw < 0:
            return WasteEstimate(raw, 0.0, "Raw SVR output was negative. Display capped at 0 kg; review the plan.")
        if raw > prepared_kg:
            return WasteEstimate(raw, prepared_kg, "Raw SVR output exceeded prepared kg. Display capped at planned quantity; review the plan.")
        return WasteEstimate(raw, raw)
