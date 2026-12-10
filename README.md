# Smart Buffet Food Waste Decision Support System

A university Capstone Streamlit prototype that combines an **existing trained SVR model** with **transparent rule-based preparation guidance**. Written in Python with object-oriented services and a local SQLite database.

## What the manager can do

- Enter a **pre-service food preparation plan** (food, meal, date, kg prepared, estimated customers, weather, price category, promotions/holiday/Ramadan flags).
- See **predicted waste (kg)**, planned quantity and preparation advice. Waste percentages remain internal.
- Get an operational suggestion: **Maintain** (<10%), **Review** (10–15%), **Consider reducing** (>15%). These rules are provisional and not optimized quantities.
- Save one prediction per **date + food + meal**; saving another for the same key replaces the old prediction only if no actual measurement has been recorded.
- View daily totals, food comparisons, weekly/monthly trends, and downloadable CSV reports.
- After service, record **measured actual waste (kg)** and compare it with matched predictions.

## Simplified manager interface

Four pages: Dashboard, Waste Prediction, Recommendations, Analytics & Reports. The technical Model Information page and simulated-history checkbox are removed from the UI; model results remain in `data/model_comparison.csv`. Streamlit's default toolbar is minimized, the top menu/deploy button are hidden by CSS (version-dependent), Plotly modebars are hidden, and warnings that affect reliability remain visible. The model, thresholds and SQLite schema are unchanged. The recommendation engine also compares the waste weight of consecutive predictions for the same plan. The two previously revised diagrams are included; the class and activity diagrams remain design references and do not show every added helper or comparison.

To update an existing installation, stop Streamlit and extract this ZIP into the parent folder of your existing `Smart_Buffet_DSS` directory, overwriting matching project files. Your `.venv` and `data/prediction_history.sqlite3` are not included in the ZIP and should be preserved (back up the database first). The old `app_pages/model_info.py` can be deleted if present; it is no longer imported. Restart the application.

## November interface update

- Automatic price category, editable by the manager. No weather API or temperature change.
- All four pages use readable labels and ordinary hyphens. Percentages and the rules legend are hidden.
- Preparation advice uses the existing thresholds, with priority ordering by action and predicted kg. When only quantity changes between consecutive predictions in the same browser session, the app displays the change in predicted kg and a demand warning for reductions. Corrected estimates are not compared.
- No automatic shortage detection or quantity optimization: demand and portion-size data are not available.
- The summary download is removed; CSV remains. No database migration or model retraining is required.

## Quick start (Ubuntu / VS Code)

Requires Python 3.11–3.13. Unzip the project, open its folder in VS Code and use a terminal:

```bash
cd Smart_Buffet_DSS
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

Open your browser at **http://localhost:8501**. The SQLite file is created automatically at `data/prediction_history.sqlite3`. To stop it, press Ctrl+C in the terminal.

### If installation reports that scikit-learn 1.9.1 is unavailable

The `.joblib` model was serialized with **scikit-learn 1.9.1**. Use the Python environment in which you saved the model or install the matching release from your available package index. **Do not silently change the scikit-learn version or re-save the model**; incompatible scikit-learn versions can cause incorrect behavior. Re-export from a supported environment only if necessary.
## Machine Learning Notebook

The `Capstone_10_ML_Models.ipynb` notebook contains:

- Dataset preprocessing and feature engineering.
- Chronological training and testing split.
- Training and optimization of 10 regression models.
- Five-fold time-series cross-validation.
- Model evaluation and comparison.
- Permutation feature importance analysis.
- Final model selection and serialization.

### Running the notebook

From the main project directory, activate the virtual
environment and run:

```bash
python -m jupyter notebook Capstone_10_ML_Models.ipynb
```

### Dataset and generated files

- Dataset: `data/simulated_training_reference.csv`
- Evaluation results: `data/model_comparison.csv`
- Trained model: `models/svr_pipeline.joblib`

The dataset contains 5,000 simulated buffet operational records.

Running the complete notebook retrains the models and
overwrites the existing model and evaluation results.
## Operating workflow

1. In **Waste Prediction**, enter the service plan and click **Predict food waste**. Look at the predicted kg, recommended action and data-source warnings. The default price category is the most common category for the selected food in the simulated reference dataset; the manager can change it. Change only the preparation quantity and predict again to compare the waste weight with the previous prediction.
2. Click **Save this prediction**. Add other foods or meals for the same date. Saving a duplicate `(date, food, meal)` replaces that saved record only if no actual waste has been measured.
3. In **Dashboard**, choose the date to see daily totals and high-waste items.
4. In **Recommendations**, inspect priority items and review quantities manually before service.
5. After the buffet service, use **Analytics & Reports → Record measured actual food waste**, choosing the completed service and entering measured kg.
6. Select date/food filters to view daily/weekly/monthly charts; export a CSV with manager-friendly headings. Waste rate and correction notes are excluded from this export; original values remain in SQLite.

## How the 17 model inputs are built

Input names must match the already-trained pipeline exactly:

```
type_of_food, price, day_of_week, is_weekend, season,
ramadan_flag, holiday_flag, temperature, promotion_flag,
last_week_waste, last_year_same_day_waste, customer_count,
food_prepared_kg, meal_type, year, month, day_of_month
```

- Manager enters **food type, price category, meal type, planned kg, estimated customer count, expected temperature, Ramadan/holiday/promotion flags**, and service date.
- Date-derived features (`year`, `month`, `day_of_month`, `day_of_week`, `is_weekend`, `season`) are created automatically. The `season` feature follows the original dataset's month categories, and weekend means **Saturday or Sunday**, matching the training CSV.
- Last-week waste is a record for the exact **7-days-prior date + food + meal**. Last-year same-day is a record for the exact **previous year's date + food + meal**.
- **Measured actual waste from SQLite** is preferred, and past predictions are never used as actual waste.
- The training reference CSV is **simulated** and supplies the food categories. The manager-facing UI never uses simulated history as measured waste. The optional demo fallback remains available only in the backend for existing tests.
- If a historical value is unavailable, the model's already-fitted training **median imputation** handles it (as `NaN`), without inventing a historical observation.

## Architecture

```
Streamlit GUI (four screens)
  ├── PredictionService
  │     ├── InputValidator
  │     ├── FeatureBuilder (calendar + past measured history)
  │     ├── FoodWastePredictor (preprocessing + trained SVR pipeline)
  │     ├── RecommendationEngine (10% / 15% rules)
  │     └── PredictionRepository (SQLite persistence; PredictionRecord entity)
  ├── AnalyticsService (daily and periodic aggregation)
  └── ReportGenerator (CSV only)
```

Code is organized as `core/` (object-oriented application logic), `app_pages/` (four Streamlit screens), `models/` (user-provided SVR pipeline), `data/` (simulated reference + model results + local DB), `tests/`, and `diagrams/` (Phase 2 diagrams/requirements).

## Testing

From the project folder with the virtual environment active:

```bash
python -m pytest -q
```

Tests cover price defaults, preparation comparisons, readable chart labels, priority ordering, CSV exclusions, input validation, threshold boundaries, exact feature schema, history provenance/no future lookups, SQLite persistence, duplicate record protection, actual waste validation, aggregation, reports and real-model inference.

## Important limitations

- **Simulated training data**: the 5,000-row dataset and model metrics do not prove performance in real hotel operations.
- **Model compatibility**: the `.joblib` file requires a compatible scikit-learn version. Only load model artifacts from trusted sources; `joblib` uses pickle, which can execute code.
- **Recommendations are heuristics**, not optimal production amounts. The manager makes the final decision.
- **Estimated customers**, rather than actual customer count, must be used before service.
- The training CSV's historical columns are simulated; the app prioritizes true past measured records, with transparent missing-value imputation.
- Predictions outside `[0, planned prepared kg]` are **capped for operational display**, but a warning is shown, the recommendation is overridden to Review, and the raw SVR output is retained. This is not a repair of the ML model.
- This version is **local, single-manager SQLite storage**, not a production multi-user hotel system; add authentication, access controls, backups and stronger data validation before real deployment.
- The app does not retrain or optimize any model. The reported model metrics come from the uploaded evaluation results; they were reproduced on the original simulated test split during backend verification, not independently validated in real operations.

## Academic deliverables

- Phases 3–4: model integration, OOP prediction service, and recommendation rules.
- Phase 5: four-page Streamlit interface.
- Phase 6: Plotly visualizations, dynamic reports, and measured-actual comparisons.
- Phase 7: source code, tests, installation instructions and Phase 2 UML references.
- Phase 8 (student-led): run the app on your own machine, demonstrate a prediction, save a record, explain the rules and the diagrams, and present limitations to your supervisor.

## Verification performed before delivery

- All 43 backend tests passed in Python 3.13 with scikit-learn 1.8.0 (the supplied file was saved in 1.9.1; a version warning was observed). The original 1,696-record test split reproduced MAE 0.836430 kg, RMSE 1.167780 kg and R² 0.612534 to within numerical precision in this environment.
- Python source files compile successfully. The browser UI was not executed because Streamlit and the matching scikit-learn package are unavailable in the verification environment. Run the application and smoke-test all four pages in your original training environment before presenting.
- Design decisions made during implementation: the repository preserves predictions that already have measured outcomes; one record per date/food/meal is supported; unphysical model outputs are capped for display and override the rule to Review. The included UML diagrams are Phase 2 design references, not an exact generated description of the final code; the extra helpers, default-price selection, comparison method and removal of the Markdown summary method can be reflected in a revised class diagram.
