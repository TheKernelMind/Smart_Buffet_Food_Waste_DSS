"""Enter and compare pre-service food preparation plans."""
from datetime import date
import streamlit as st
from .shared import heading, status_indicator
from core.presentation import food_label


def render(ctx):
    heading("Waste Prediction", "Enter a food preparation plan before buffet service")

    def choose_default_price():
        st.session_state["plan_price"] = ctx.feature_builder.default_price(st.session_state["plan_food"])

    a, b, c = st.columns(3)
    with a:
        service_date = st.date_input("Service date", value=date.today(), key="plan_date")
        food_type = st.selectbox("Food type", ctx.feature_builder.valid_foods, format_func=food_label,
                                 key="plan_food", on_change=choose_default_price)
        meal_type = st.selectbox("Meal type", ["Breakfast", "Lunch", "Dinner"], key="plan_meal")
    with b:
        levels = ["Low", "Moderate", "High"]
        if "plan_price" not in st.session_state:
            choose_default_price()
        price = st.selectbox("Price category", levels, index=None, key="plan_price",
                             help="Suggested from the selected food type. Change if needed.")
        planned_kg = st.number_input("Planned food (kg)", min_value=0.1, max_value=10000.0,
                                     value=20.0, step=1.0, key="plan_quantity",
                                     help="Check that the planned amount meets expected customer demand.")
        customers = st.number_input("Estimated customers", min_value=1, max_value=100000,
                                    value=150, step=1, key="plan_customers")
    with c:
        temp = st.number_input("Expected temperature (°C)", min_value=-30.0,
                               max_value=65.0, value=30.0, step=0.5, key="plan_temperature")
        is_ramadan = st.checkbox("Ramadan service", key="plan_ramadan")
        is_holiday = st.checkbox("Holiday service", key="plan_holiday")
        is_promo = st.checkbox("Promotion active", key="plan_promo")
    plan = {
        "service_date": service_date, "food_type": food_type,
        "meal_type": meal_type, "price": price, "food_prepared_kg": planned_kg,
        "estimated_customers": customers, "temperature": temp,
        "ramadan_flag": is_ramadan, "holiday_flag": is_holiday,
        "promotion_flag": is_promo,
    }
    if st.button("Predict food waste", type="primary"):
        try:
            outcome = ctx.service.run(plan, use_simulated_reference=False, save=False)
            previous = st.session_state.get("prediction_preview")
            comparison = ctx.service.recommendation_engine.compare(previous, outcome)
            if comparison:
                outcome.record.recommendation += " " + comparison.message
                if comparison.demand_warning:
                    outcome.record.recommendation += " " + comparison.demand_warning
            st.session_state["prediction_preview"] = outcome
            st.session_state["prediction_comparison"] = comparison
            st.session_state["predicted_plan"] = dict(plan)
        except (ValueError, RuntimeError, TypeError):
            st.session_state.pop("prediction_preview", None)
            st.session_state.pop("prediction_comparison", None)
            st.error("Could not calculate the prediction. Check your inputs and try again.")
    preview = st.session_state.get("prediction_preview")
    if not preview:
        return
    if plan != st.session_state.get("predicted_plan"):
        st.info("Your plan has changed. Select Predict food waste to update the result.")
        return
    rec = preview.record
    st.divider()
    st.subheader("Latest predicted result")
    st.caption(f"{rec.service_date} - {rec.meal_type} - {food_label(rec.food_type)}")
    left, right = st.columns(2)
    left.metric("Predicted food waste", f"{rec.predicted_waste_kg:.2f} kg")
    right.metric("Preparation quantity", f"{rec.planned_kg:.2f} kg")
    st.write("**Action:** " + status_indicator(rec.recommendation_status))
    st.write(preview.recommendation.message)
    comparison = st.session_state.get("prediction_comparison")
    if comparison:
        st.subheader("Effect of changing preparation quantity")
        st.caption("Compared with your previous prediction for the same plan, with other inputs unchanged.")
        a, b = st.columns(2)
        a.metric("Previous predicted waste", f"{comparison.previous_waste_kg:.2f} kg")
        b.metric("New predicted waste", f"{comparison.current_waste_kg:.2f} kg",
                 delta=f"{comparison.waste_change_kg:+.2f} kg", delta_color="inverse")
        st.write(f"Preparation: {comparison.previous_prepared_kg:.2f} kg to {comparison.current_prepared_kg:.2f} kg")
        st.info(comparison.message)
        if comparison.demand_warning:
            st.warning(comparison.demand_warning)
    if rec.correction_note:
        st.error("The estimate was adjusted to a possible food quantity. Review the plan before acting.")
    outside_range = (
        not 2.77 <= rec.planned_kg <= 87.63
        or not 34 <= rec.estimated_customers <= 425
        or not 13.4 <= rec.temperature <= 47.4
        or not "2024-01-01" <= rec.service_date <= "2026-09-30"
    )

    missing_history = any(
        v is None for v in (rec.last_week_waste, rec.last_year_same_day_waste)
    )

    if outside_range and missing_history:
        st.warning("Limited historical data and inputs outside the training range may reduce prediction reliability.")
    elif outside_range:
        st.warning("This plan is outside the model's training range.")
    elif missing_history:
        st.warning("Some past waste data is unavailable. Typical values are used instead.")
    st.caption("Saving replaces an existing plan for the same date, food and meal unless actual waste has been recorded.")
    if st.button("Save this prediction", type="primary", key="save_preview"):
        try:
            saved_id = ctx.repository.save(rec)
            st.success(f"Saved prediction record #{saved_id}.")
        except ValueError as exc:
            st.error(str(exc))
        except Exception:
            st.error("Could not save the prediction. Check that the database is available.")
