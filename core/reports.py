"""Manager-friendly CSV exports; database fields remain unchanged."""
import pandas as pd
from .analytics import AnalyticsService
from .presentation import manager_frame


class ReportGenerator:
    def __init__(self, analytics: AnalyticsService):
        self.analytics = analytics

    @staticmethod
    def csv_bytes(frame: pd.DataFrame) -> bytes:
        visible = frame.drop(columns=["correction_note", "waste_rate_pct"], errors="ignore")
        return manager_frame(visible).to_csv(index=False).encode("utf-8-sig")
