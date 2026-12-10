"""Shared manager-friendly rendering helpers."""
import streamlit as st
import pandas as pd
from core.presentation import manager_frame, prioritize, build_chart


def heading(title: str, subtitle: str):
    st.title(title)
    st.caption(subtitle)


def status_indicator(status: str) -> str:
    return {"Maintain": "🟢 Maintain", "Review": "🟠 Review",
            "Consider reducing": "🔴 Consider reducing"}.get(status, status)


def summary_cards(stats: dict):
    c1, c2, c3 = st.columns(3)
    c1.metric("Planned preparation", f"{stats['planned_kg']:,.1f} kg")
    c2.metric("Predicted waste", f"{stats['predicted_kg']:,.1f} kg")
    c3.metric("Plans to consider reducing", stats["high_risk"])


def show_records(frame: pd.DataFrame, include_actual: bool = False, include_advice: bool = False):
    if frame.empty:
        st.info("No saved predictions match these filters.")
        return
    visible = ["service_date", "food_type", "meal_type", "planned_kg",
               "predicted_waste_kg", "recommendation_status"]
    if include_actual:
        visible.append("actual_waste_kg")
    if include_advice:
        visible.append("recommendation")
    view = manager_frame(frame[visible])
    for col in ("Planned Quantity (kg)", "Predicted Waste (kg)", "Actual Waste (kg)"):
        if col in view:
            view[col] = pd.to_numeric(view[col], errors="coerce").round(2)
    view["Recommended Action"] = view["Recommended Action"].map(status_indicator)
    st.dataframe(view, hide_index=True, use_container_width=True)
    if frame["correction_note"].fillna("").ne("").any():
        st.warning("Some estimates required adjustment. Review these plans before acting.")


def plot_chart(data, *, kind, x, y, title, color=None):
    if not data.empty:
        st.plotly_chart(build_chart(data, kind=kind, x=x, y=y, title=title, color=color),
                        use_container_width=True, config={"displayModeBar": False, "scrollZoom": False})
