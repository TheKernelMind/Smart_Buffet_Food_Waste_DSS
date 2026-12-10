"""Prioritized actionable alerts and transparent rule thresholds."""
from datetime import date, timedelta
import streamlit as st
from .shared import heading, show_records, prioritize


def render(ctx):
    heading("Recommendations", "Review food preparation plans")
    a, b = st.columns(2)
    with a:
        start = st.date_input("From", value=date.today() - timedelta(days=30), key="recommend_from")
    with b:
        end = st.date_input("To", value=date.today() + timedelta(days=7), key="recommend_to")
    if start > end:
        st.error("Start date must be on or before end date.")
        return
    frame = ctx.analytics.records(start, end)
    if frame.empty:
        st.info("No saved predictions for this period.")
        return
    high = frame[frame["recommendation_status"] == "Consider reducing"]
    mid = frame[frame["recommendation_status"] == "Review"]
    low = frame[frame["recommendation_status"] == "Maintain"]
    x, y, z = st.columns(3)
    x.metric("Consider reducing", len(high))
    y.metric("Review", len(mid))
    z.metric("Maintain", len(low))
    st.subheader("Food plans needing attention first")
    show_records(prioritize(frame), include_advice=True)
    st.warning("Check expected demand before reducing food quantities.")
