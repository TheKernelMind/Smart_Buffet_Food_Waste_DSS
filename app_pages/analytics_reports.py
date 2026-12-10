"""Interactive trend charts, actual waste input, matched comparisons and exports."""
from datetime import date, timedelta
import streamlit as st
from .shared import heading, summary_cards, show_records, plot_chart
from core.presentation import food_label


def render(ctx):
    heading("Analytics & Reports", "Analyze recorded predictions and measured waste")
    if st.session_state.pop("actual_saved", False):
        st.success("Actual waste saved.")
    a, b, c = st.columns(3)
    start = a.date_input("From date", value=date.today() - timedelta(days=90), key="analytics_start")
    end = b.date_input("To date", value=date.today(), key="analytics_end")
    foods = ["All"] + ctx.feature_builder.valid_foods
    food = c.selectbox("Food filter", foods, format_func=food_label)
    if start > end:
        st.error("From date must be on or before To date.")
        return
    frame = ctx.analytics.records(start, end, food_type=food)
    stats = ctx.analytics.summary(frame)
    summary_cards(stats)
    if frame.empty:
        st.info("No saved prediction records in the selected period. Save predictions first.")
    else:
        tab1, tab2, tab3 = st.tabs(["Daily trends", "Food comparisons", "Weekly & monthly"])
        with tab1:
            plot_chart(ctx.analytics.daily(frame), kind="line", x="service_date", y="predicted_waste_kg", title="Daily predicted waste (kg)")
        with tab2:
            plot_chart(ctx.analytics.by_food(frame), kind="bar", x="food_type", y="predicted_waste_kg", title="Waste by food type (kg)")
        with tab3:
            weekly, monthly = st.columns(2)
            with weekly:
                plot_chart(ctx.analytics.periodic(frame, "W"), kind="bar", x="period", y="predicted_waste_kg", title="Weekly predictions (kg)")
            with monthly:
                plot_chart(ctx.analytics.periodic(frame, "M"), kind="bar", x="period", y="predicted_waste_kg", title="Monthly predictions (kg)")
        st.subheader("Saved records")
        show_records(frame, include_actual=True)
        if stats["measured_records"]:
            st.info(f"Measured waste: **{stats['measured_waste_kg']:.2f} kg** vs predicted **{stats['matched_prediction_kg']:.2f} kg** on the same {stats['measured_records']} measured record(s).")
            matched = frame[frame["actual_waste_kg"].notna()].copy()
            matched = matched.groupby("service_date", as_index=False)[["predicted_waste_kg", "actual_waste_kg"]].sum()
            paired = matched.melt(id_vars="service_date", var_name="Series", value_name="Waste (kg)")
            paired["Series"] = paired["Series"].map({"predicted_waste_kg": "Predicted", "actual_waste_kg": "Actual"})
            plot_chart(paired, kind="line", x="service_date", y="Waste (kg)", color="Series", title="Predicted vs actual (matched records only)")
        else:
            st.caption("Record actual waste after service to compare results.")
        st.subheader("Export a report")
        st.download_button("Download records (CSV)", ctx.reporter.csv_bytes(frame),
                           file_name=f"buffet_predictions_{start}_{end}.csv", mime="text/csv")
    st.divider()
    st.subheader("Record actual food waste")
    available = ctx.analytics.records(end_date=date.today())
    if available.empty:
        st.caption("No saved records with a service date on or before today.")
        return
    options = {f"#{row['id']} - {row['service_date']} - {food_label(row['food_type'])} - {row['meal_type']}": int(row['id'])
               for _, row in available.iterrows()}
    selected = st.selectbox("Select the finished service", list(options))
    chosen = ctx.repository.get(options[selected])
    current = chosen.get("actual_waste_kg")
    st.caption(f"Planned: {chosen['planned_kg']:.2f} kg - Predicted: {chosen['predicted_waste_kg']:.2f} kg - Existing actual: {current if current is not None else 'not recorded'}")
    with st.form("actual_form"):
        measured = st.number_input("Measured food waste (kg)", min_value=0.0,
                                   max_value=float(chosen["planned_kg"]), value=float(current) if current is not None else 0.0,
                                   step=0.1, key=f"measured_{options[selected]}")
        submitted = st.form_submit_button("Save actual waste")
    if submitted:
        try:
            ctx.repository.record_actual(options[selected], measured)
            st.session_state["actual_saved"] = True
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))
