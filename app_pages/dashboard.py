"""Daily decision overview."""
from datetime import date
import streamlit as st
from .shared import heading, show_records, summary_cards, plot_chart, prioritize
from core.presentation import food_label


def render(ctx):
    heading("Daily Dashboard", "Predicted food waste and operational attention areas")
    selected = st.date_input("Service date", value=date.today(), key="dashboard_date")
    frame = ctx.analytics.records(selected, selected)
    stats = ctx.analytics.summary(frame)
    summary_cards(stats)
    if frame.empty:
        st.info("No predictions saved for this date. Use the Waste Prediction page to add a food plan.")
    else:
        st.subheader("Food plans and recommendations")
        show_records(prioritize(frame))
        st.subheader("Waste by food type")
        plot_chart(ctx.analytics.by_food(frame), kind="bar", x="food_type",
                   y="predicted_waste_kg", title="Predicted waste by food (kg)")
        alerts = frame.loc[frame["recommendation_status"] == "Consider reducing", "food_type"]
        if not alerts.empty:
            st.warning("Review high-waste items: " + ", ".join(alerts.map(food_label).tolist()))
    st.caption("Recommendations are guidance, not exact preparation targets.")
