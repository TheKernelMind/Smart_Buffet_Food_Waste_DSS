"""Manager-facing names; internal model and database names stay unchanged."""
LABELS = {
    'id': 'Record ID', 'service_date': 'Service Date', 'food_type': 'Food Type',
    'meal_type': 'Meal Type', 'price': 'Price Category', 'planned_kg': 'Planned Quantity (kg)',
    'estimated_customers': 'Estimated Customers', 'temperature': 'Expected Temperature (°C)',
    'ramadan_flag': 'Ramadan Service', 'holiday_flag': 'Holiday Service',
    'promotion_flag': 'Promotion Active', 'predicted_waste_kg': 'Predicted Waste (kg)',
    'raw_prediction_kg': 'Raw Model Estimate (kg)', 'recommendation_status': 'Recommended Action',
    'recommendation': 'Preparation Advice', 'last_week_waste': 'Last Week Waste (kg)',
    'last_week_source': 'Last Week Data Source', 'last_year_same_day_waste': 'Last Year Waste (kg)',
    'last_year_source': 'Last Year Data Source', 'actual_waste_kg': 'Actual Waste (kg)',
    'created_at': 'Created At', 'updated_at': 'Updated At', 'period': 'Period',
    'Series': 'Waste Type', 'Waste (kg)': 'Waste (kg)', 'count': 'Food Plans',
}


def food_label(value):
    return str(value).replace('_', ' ')


def plain_text(value):
    return str(value).replace('–', '-').replace('—', '-')


def manager_frame(frame):
    """Copy display data; do not mutate data used in inference or storage."""
    result = frame.copy()
    if 'food_type' in result:
        result['food_type'] = result['food_type'].map(food_label)
    for col in ('ramadan_flag', 'holiday_flag', 'promotion_flag'):
        if col in result:
            result[col] = result[col].map({0: 'No', 1: 'Yes'})
    for col in ('last_week_source', 'last_year_source'):
        if col in result:
            result[col] = result[col].replace({'Missing: training-median imputation': 'Unavailable - typical value used',
                                               'Measured record': 'Recorded actual waste',
                                               'Simulated demo record': 'Simulated reference'})
    if "recommendation" in result:
        result["recommendation"] = result["recommendation"].map(plain_text, na_action="ignore")
    return result.rename(columns=LABELS)


def prioritize(frame):
    order = frame["recommendation_status"].map({"Consider reducing": 0, "Review": 1, "Maintain": 2})
    return (frame.assign(_priority=order).sort_values(["_priority", "predicted_waste_kg"], ascending=[True, False])
            .drop(columns="_priority"))


def build_chart(data, *, kind, x, y, title, color=None):
    import plotly.express as px
    data = data.copy()
    if "food_type" in data:
        data["food_type"] = data["food_type"].map(food_label)
    if x == "period":
        data[x] = data[x].str.replace("/", " to ", regex=False)
    fn = px.bar if kind == "bar" else px.line
    kwargs = dict(data_frame=data, x=x, y=y, title=title, labels=LABELS)
    if color:
        kwargs["color"] = color
    fig = fn(**kwargs)
    fig.update_layout(margin=dict(l=10, r=10, t=55, b=15),
                      legend_title_text="", height=370, yaxis_rangemode="tozero")
    if kind == "line":
        fig.update_traces(mode="lines+markers")
    return fig


