"""SQLite persistence for unique date + food + meal plans and measured outcomes."""
import sqlite3
import math
from contextlib import contextmanager
from datetime import date
from pathlib import Path
import pandas as pd
from .record import PredictionRecord


class PredictionRepository:
    def __init__(self, db_path):
        self.__db_path = Path(db_path)
        self.__db_path.parent.mkdir(parents=True, exist_ok=True)
        self._create_schema()

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(str(self.__db_path), timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _create_schema(self):
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    service_date TEXT NOT NULL,
                    food_type TEXT NOT NULL,
                    meal_type TEXT NOT NULL,
                    price TEXT NOT NULL,
                    planned_kg REAL NOT NULL CHECK (planned_kg > 0),
                    estimated_customers INTEGER NOT NULL CHECK (estimated_customers > 0),
                    temperature REAL NOT NULL,
                    ramadan_flag INTEGER NOT NULL,
                    holiday_flag INTEGER NOT NULL,
                    promotion_flag INTEGER NOT NULL,
                    predicted_waste_kg REAL NOT NULL CHECK (predicted_waste_kg >= 0),
                    raw_prediction_kg REAL NOT NULL,
                    waste_rate_pct REAL NOT NULL CHECK (waste_rate_pct >= 0),
                    recommendation_status TEXT NOT NULL,
                    recommendation TEXT NOT NULL,
                    last_week_waste REAL,
                    last_week_source TEXT NOT NULL,
                    last_year_same_day_waste REAL,
                    last_year_source TEXT NOT NULL,
                    correction_note TEXT,
                    actual_waste_kg REAL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(service_date, food_type, meal_type),
                    CHECK(actual_waste_kg IS NULL OR (actual_waste_kg >= 0 AND actual_waste_kg <= planned_kg))
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS predictions_day ON predictions(service_date)")

    def save(self, record: PredictionRecord) -> int:
        """Create/update a plan only while it has no measured outcome."""
        columns = list(record.__dataclass_fields__)
        vals = [getattr(record, column) for column in columns]
        placeholders = ", ".join(["?"] * len(columns))
        names = ", ".join(columns)
        updates = ", ".join([f"{name} = excluded.{name}" for name in columns if name not in ("service_date", "food_type", "meal_type")])
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            previous = conn.execute("SELECT actual_waste_kg FROM predictions WHERE service_date=? AND food_type=? AND meal_type=?", (record.service_date, record.food_type, record.meal_type)).fetchone()
            if previous is not None and previous["actual_waste_kg"] is not None:
                raise ValueError("This service already has measured waste. Its original prediction cannot be overwritten.")
            conn.execute(f"""
                INSERT INTO predictions ({names}) VALUES ({placeholders})
                ON CONFLICT(service_date, food_type, meal_type) DO UPDATE SET
                    {updates}, actual_waste_kg = NULL, updated_at = CURRENT_TIMESTAMP
            """, vals)
            found = conn.execute("""
                SELECT id FROM predictions
                WHERE service_date=? AND food_type=? AND meal_type=?
            """, (record.service_date, record.food_type, record.meal_type)).fetchone()
        return int(found["id"])

    def get(self, record_id: int) -> dict | None:
        with self._connect() as conn:
            found = conn.execute("SELECT * FROM predictions WHERE id=?", (record_id,)).fetchone()
        return dict(found) if found else None

    def list_records(self, start_date=None, end_date=None, food_type=None, meal_type=None) -> pd.DataFrame:
        clauses = []
        params = []
        for name, value, operator in (("service_date",start_date,">="),
                                      ("service_date",end_date,"<="),
                                      ("food_type",food_type,"="),
                                      ("meal_type",meal_type,"=")):
            if value is not None and value != "All":
                clauses.append(f"{name} {operator} ?")
                params.append(str(value))
        query = "SELECT * FROM predictions"
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY service_date DESC, meal_type, food_type"
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        # Keep column schema for UI/reporting even when there are no records.
        if rows:
            return pd.DataFrame([dict(row) for row in rows])
        with self._connect() as conn:
            names = [row[1] for row in conn.execute("PRAGMA table_info(predictions)")]
        return pd.DataFrame(columns=names)

    def lookup_actual(self, historical_date, food_type: str, meal_type: str) -> float | None:
        """Use recorded outcomes ONLY, never past predictions as substitute for actuals."""
        with self._connect() as conn:
            row = conn.execute("""
                SELECT actual_waste_kg FROM predictions
                WHERE service_date=? AND food_type=? AND meal_type=?
                  AND actual_waste_kg IS NOT NULL
            """, (str(historical_date), food_type, meal_type)).fetchone()
        return float(row["actual_waste_kg"]) if row else None

    def record_actual(self, record_id: int, measured_kg: float):
        """Attach a measured quantity to a historical/current service record."""
        row = self.get(record_id)
        if row is None:
            raise ValueError("Prediction record not found.")
        if date.fromisoformat(row["service_date"]) > date.today():
            raise ValueError("Cannot record actual waste before the service date.")
        if not math.isfinite(measured_kg) or measured_kg < 0 or measured_kg > float(row["planned_kg"]):
            raise ValueError("Actual waste must be between 0 and planned prepared kg.")
        with self._connect() as conn:
            conn.execute("""
                UPDATE predictions SET actual_waste_kg=?, updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            """, (float(measured_kg), int(record_id)))

    def delete(self, record_id: int) -> bool:
        with self._connect() as conn:
            result = conn.execute("DELETE FROM predictions WHERE id=?", (int(record_id),))
        return result.rowcount > 0
