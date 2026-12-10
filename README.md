# Smart Buffet Food Waste Decision Support System

This project was developed as part of my Capstone at Zayed University. Its purpose is to help buffet managers identify potential food waste before service and make better-informed food preparation decisions.

The system combines a trained Support Vector Regression (SVR) model with rule-based recommendations. It was developed using Python, Streamlit, object-oriented programming and SQLite.

## Main features

- Predict food waste in kilograms before buffet service.
- Provide preparation recommendations based on expected waste.
- Compare predicted waste when the planned preparation quantity changes.
- Save and review predictions by date, food type and meal type.
- Record actual food waste after service.
- Compare predicted and measured waste.
- Explore daily, weekly and monthly trends through interactive charts.
- Export operational records as CSV files.

## System interface

The application consists of four pages:

| Page | Purpose |
| --- | --- |
| Dashboard | View daily preparation plans, predicted waste and priority items. |
| Waste Prediction | Enter preparation details and generate a prediction. |
| Recommendations | Review preparation advice before service. |
| Analytics & Reports | Record actual waste, explore trends and export records. |

## Machine learning

The notebook `Capstone_10_ML_Models.ipynb` documents the machine learning experiments using a simulated dataset of 5,000 buffet operational records.

The experimental workflow includes:

- Data preprocessing and feature engineering.
- Chronological training and testing.
- Training and hyperparameter optimization of ten regression models.
- Five-fold time-series cross-validation.
- Model evaluation and comparison.
- Permutation feature importance analysis.
- Model selection and serialization.

The selected SVR model achieved the following results on the simulated test dataset of 1,696 records:

| Metric | Result |
| --- | ---: |
| MAE | 0.8364 kg |
| RMSE | 1.1678 kg |
| R² | 0.6125 |

These results describe prediction performance on simulated data, not measured food waste reductions in actual restaurants.

### Input features

The trained pipeline uses 17 input features:

```
type_of_food, price, day_of_week, is_weekend, season,
ramadan_flag, holiday_flag, temperature, promotion_flag,
last_week_waste, last_year_same_day_waste, customer_count,
food_prepared_kg, meal_type, year, month, day_of_month
```

The manager enters the service date, food type, meal type, planned preparation quantity, estimated customers, expected temperature, price category and relevant calendar or promotion indicators.

Calendar features are calculated automatically. The season categories and Saturday–Sunday weekend definition follow the training dataset. The application suggests the most common price category for the selected food, which the manager can change.

Historical waste is retrieved from measured records for the same food and meal, either seven days earlier or on the corresponding date in the previous year. When no matching record exists, the trained pipeline uses median imputation. Previous predictions and simulated historical values are not treated as measured waste in the manager interface. A simulated-history fallback is retained in the backend for testing.

## Preparation recommendations

The recommendation engine calculates expected waste as a percentage of the planned preparation quantity:

| Predicted waste rate | Recommendation |
| --- | --- |
| Below 10% | Maintain |
| 10%–15% (inclusive) | Review |
| Above 15% | Consider reducing |

The percentage is used internally, while the interface displays predicted waste in kilograms and the recommended action. These thresholds are practical rules rather than validated optimal preparation quantities.

When only the preparation quantity changes between consecutive predictions in the same session, the system shows the difference in expected waste. A reduction in planned quantity also triggers a reminder to check expected demand. Corrected predictions are excluded from these comparisons.

## Installation

The project requires Python 3.11–3.13. From the project directory, run the following commands on Ubuntu:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

Open http://localhost:8501 in your browser. The SQLite database is created automatically at `data/prediction_history.sqlite3`.

Press `Ctrl+C` in the terminal to stop the application.

### Model compatibility

The saved model was serialized using scikit-learn 1.9.1. If this version is unavailable, use the original training environment or a compatible installation. Do not silently change the version or re-save the model, as this may affect compatibility.

## Running the machine learning notebook

With the virtual environment active, run the following command from the project directory:

```bash
python -m jupyter notebook Capstone_10_ML_Models.ipynb
```

The notebook uses the following files:

| File | Purpose |
| --- | --- |
| `data/simulated_training_reference.csv` | Simulated dataset |
| `data/model_comparison.csv` | Model evaluation results |
| `models/svr_pipeline.joblib` | Saved SVR pipeline |

Running the complete notebook retrains the models and overwrites the existing evaluation results and model file.

## Using the application

1. Open **Waste Prediction**, enter the preparation plan and select **Predict food waste**.
2. Review the predicted waste, recommended action and any reliability warnings.
3. Save the prediction and add other foods or meals as needed.
4. Use the **Dashboard** and **Recommendations** pages to review preparation plans before service.
5. After service, open **Analytics & Reports** and record measured food waste.
6. Review predicted and actual waste, filter historical records and export a CSV report if needed.

Each saved record is identified by its date, food type and meal type. A prediction can be replaced only before actual waste has been recorded. Waste percentages and correction notes are excluded from the manager-facing CSV export, while original values remain in the database.

## System architecture

The application separates the user interface, prediction logic, data storage and reporting.

```
Streamlit GUI
├── PredictionService
│   ├── InputValidator
│   ├── FeatureBuilder
│   ├── FoodWastePredictor
│   ├── RecommendationEngine
│   └── PredictionRepository
├── AnalyticsService
└── ReportGenerator
```

### Project structure

| File or directory | Description |
| --- | --- |
| `streamlit_app.py` | Main application entry point |
| `app_pages/` | Streamlit interface pages |
| `core/` | Object-oriented application logic |
| `data/` | Dataset and evaluation results |
| `models/` | Trained machine learning pipeline |
| `tests/` | Automated software tests |
| `diagrams/` | Design and requirements documentation |
| `requirements.txt` | Python dependencies |
| `Capstone_10_ML_Models.ipynb` | Machine learning experiments |

The class and activity diagrams are design references and may not reflect every helper or later interface change.

## Software testing

To run the automated tests, activate the virtual environment and execute:

```bash
python -m pytest -q
```

The tests cover input validation, feature engineering, historical waste retrieval, recommendation thresholds, prediction safeguards, database operations, preparation comparisons, analytics, CSV reports and model inference.

During previous backend verification, all 43 tests passed and the Python source files compiled successfully. The model's reported test metrics were also reproduced to within numerical precision. The verification environment used Python 3.13 and scikit-learn 1.8.0, which produced a model version compatibility warning. The browser interface was not independently tested in that environment.

## Limitations

- The model was trained on simulated data and requires validation using actual buffet records.
- Recommendations support managerial judgment rather than determine optimal preparation quantities. The system cannot automatically detect shortages.
- Customer attendance is estimated before service. Demand and portion-size information are not available for quantity optimization.
- Historical inputs may be missing, in which case the model uses its fitted imputation procedure.
- Predictions outside the physically possible range of zero to the planned preparation quantity are capped for display. The original prediction is retained, a warning is shown and the recommendation changes to Review.
- The application runs locally using SQLite and is designed for a single-manager environment. Authentication, access controls, backups and stronger data validation would be needed before commercial deployment.
- Saving new operational records does not automatically retrain the model.
- Only load trusted Joblib model files, as pickle-based serialization can execute code.

## Academic context

This repository contains the machine learning experiments, trained model, application source code, design documentation and automated tests developed for the Capstone project.

The current system is a research prototype intended to demonstrate the technical feasibility of predictive decision support for buffet food waste management. Further evaluation using real restaurant data is necessary before its operational effectiveness can be established.
out.write_text(readme, encoding='utf-8')
print(out.exists(), len(readme.split()))
