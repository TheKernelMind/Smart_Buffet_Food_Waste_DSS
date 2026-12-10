# Smart Buffet Food Waste Decision Support System — Phase 2 requirements

## Scope
- **Primary actor:** Buffet manager.
- **Interface:** Python Streamlit, organized into four pages: Dashboard, Prediction, Recommendations, and Analytics & Reports. (Simplified manager interface; revised use case and architecture images are included; class and activity images are design references.)
- **Prediction:** Load the existing scikit-learn preprocessing-plus-SVR pipeline; output predicted food waste in kg per food/meal/date record.
- **Inputs:** Use the same 17 engineered model inputs. The user supplies the intended service date, food and meal type, planned food-prepared quantity, and expected customer count, plus other available features; derive year/month/day automatically. Historical waste inputs should be obtained from data available before service when possible; pipeline-impute missing values.
- **Recommendations:** waste rate (%) = 100 * predicted waste (kg) / planned food prepared (kg). Provisional rules: below 10% maintain; 10% to 15% inclusive review; above 15% consider reducing. Thresholds are heuristic rules from simulated data, not an optimal quantity calculator. Keep percentages internal. Compare consecutive predictions for identical plans except quantity, and warn about meeting expected demand. Price defaults to the most frequent category per food in the reference dataset, with manual override.
- **Data:** SQLite to persist prediction records and optional measured waste; historical CSV provides food categories; simulated historical fallback is not exposed in the manager interface.
- **Reports:** Daily totals, per-food results, trend comparisons and downloadable CSV with friendly labels and without correction notes or waste percentages; compare prediction vs actual only where actual data was captured.
- **Design:** OOP services for validation, feature building, inference, recommendations, persistence, analytics and exports.
- **Quality requirements:** Validate missing/invalid inputs; warn about physically implausible predictions; avoid data leakage and using post-service values as pre-service inputs; never silently treat generated historical features as actual measurements; verify predicted outputs match the saved pipeline; retain unit kg consistently.

## Artifacts
1. Use Case Diagram — Manager interactions
2. Class Diagram — Proposed OOP classes and dependencies
3. Activity Diagram — Complete prediction and recommendation workflow
4. System Architecture Diagram — Application layers and data flows

These diagrams describe proposed implementation; they are not evidence that features have been built or tested.
