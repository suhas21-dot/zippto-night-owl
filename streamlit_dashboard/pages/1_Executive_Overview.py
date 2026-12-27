from __future__ import annotations

from pathlib import Path
import sys

import streamlit as st


APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from utils.charts import grouped_bar_chart, line_chart
from utils.data_loader import apply_global_filters, load_dashboard_data
from utils.metrics import (
    dashboard_kpis,
    format_inr,
    format_inr_compact,
    format_pct,
)
from utils.ui import (
    insight_card,
    finish_page_render,
    render_global_filters,
    section_header,
    set_page,
)


set_page(
    "Executive Overview",
    "Leadership view of scale, GMV, contribution, service quality and demand.",
)
data = load_dashboard_data()
filters = render_global_filters(data)
filtered, cost_filtered, fixed_cost = apply_global_filters(data, filters)

if filtered.empty:
    st.warning("No orders match the selected filters.")
    st.stop()

kpis = dashboard_kpis(filtered, fixed_cost)

st.markdown(
    """
    <div class="zippto-card zippto-hero">
        <div class="zippto-kicker">EXECUTIVE VERDICT</div>
        <h2>Modify the midnight–4 AM service, not blanket-continue it.</h2>
        <p>Night demand is real, but current operating contribution is negative
        after fixed night-store costs. Preserve the service where density and
        incremental contribution are credible.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

row1 = st.columns(3, gap="medium")
row1[0].metric("Orders", f"{kpis['orders']:,.0f}")
row1[1].metric(
    "Gross GMV",
    format_inr_compact(kpis["gross_gmv"]),
)
row1[2].metric(
    "Net GMV",
    format_inr_compact(kpis["net_gmv"]),
)
st.caption(
    f"Exact GMV: Gross {format_inr(kpis['gross_gmv'])} · "
    f"Net {format_inr(kpis['net_gmv'])}."
)
row1b = st.columns(2, gap="medium")
row1b[0].metric("AOV", format_inr(kpis["aov"]))
row1b[1].metric("Night order share", format_pct(kpis["night_share"]))

row2 = st.columns(3, gap="medium")
scope_description = (
    "Day + Night orders"
    if filters["hour_band"] == "All"
    else f"{filters['hour_band']} orders"
)
row2[0].metric(
    "Variable",
    format_inr(kpis["variable_contribution_per_order"]),
)
row2[1].metric(
    "Operating",
    format_inr(kpis["operating_contribution_per_order"])
    if kpis["operating_contribution_per_order"] is not None
    else "N/A",
)
row2[2].metric("On-time", format_pct(kpis["on_time_pct"]))
row2b = st.columns(2, gap="medium")
row2b[0].metric("Refund rate", format_pct(kpis["refund_rate"]))
row2b[1].metric(
    "Repeat rate",
    format_pct(kpis["repeat_rate"])
    if kpis["repeat_rate"] is not None
    else "N/A",
)
st.caption(
    f"Variable contribution/order is before fixed costs; operating "
    f"contribution/order is after applicable fixed costs. These Scenario A "
    f"metrics are {scope_description.lower()} averages for the selected "
    f"{filters['analysis_period']} scope, not night-only unless Time band is "
    "Night. Shared night-store costs are not allocated to an experiment arm."
)

if filters["experiment_group"] != "All":
    st.caption(
        "Experiment-group filters show order-level variable economics. "
        "Shared night-store fixed costs are intentionally not allocated "
        "to an experiment arm."
    )

section_header(
    "Demand and financial scale",
    "Interactive views update with the global filters.",
)

hour_summary = (
    filtered.groupby("hour_band", as_index=False)
    .agg(
        orders=("order_id", "count"),
        gross_gmv=("gmv", "sum"),
        net_gmv=("net_gmv", "sum"),
        variable_contribution=("variable_contribution_scen_a", "sum"),
    )
)
hour_summary["aov"] = hour_summary["gross_gmv"] / hour_summary["orders"]
hour_summary["variable_per_order"] = (
    hour_summary["variable_contribution"] / hour_summary["orders"]
)

left, right = st.columns(2)
with left:
    st.plotly_chart(
        grouped_bar_chart(
            hour_summary,
            "hour_band",
            ["orders"],
            "Orders by time band",
            ["#58C8A5"],
        ),
        width="stretch",
    )
with right:
    st.plotly_chart(
        grouped_bar_chart(
            hour_summary,
            "hour_band",
            ["gross_gmv", "net_gmv"],
            "Gross vs net GMV by time band",
            ["#9695C9", "#58C8A5"],
            currency=True,
            series_labels={
                "gross_gmv": "Gross GMV",
                "net_gmv": "Net GMV",
            },
        ),
        width="stretch",
    )

weekly = (
    filtered.groupby(["week_start", "week_label", "hour_band"], as_index=False)
    .agg(
        orders=("order_id", "count"),
        gross_gmv=("gmv", "sum"),
    )
    .sort_values("week_start")
)
weekly_pivot = weekly.pivot(
    index="week_label",
    columns="hour_band",
    values="orders",
).fillna(0)
weekly_pivot = weekly_pivot.reset_index()
order_columns = [
    column for column in ["Night", "Day"] if column in weekly_pivot.columns
]
if order_columns:
    st.plotly_chart(
        line_chart(
            weekly_pivot,
            "week_label",
            order_columns,
            "Weekly order trend",
            ["#58C8A5", "#9695C9"],
        ),
        width="stretch",
    )
weekly_gmv_pivot = (
    weekly.pivot(
        index="week_label",
        columns="hour_band",
        values="gross_gmv",
    )
    .fillna(0)
    .reset_index()
)
gmv_columns = [
    column for column in ["Night", "Day"] if column in weekly_gmv_pivot.columns
]
if gmv_columns:
    st.plotly_chart(
        line_chart(
            weekly_gmv_pivot,
            "week_label",
            gmv_columns,
            "Weekly gross GMV trend",
            ["#58C8A5", "#9695C9"],
            series_labels={column: f"{column} GMV" for column in gmv_columns},
            currency=True,
        ),
        width="stretch",
    )

city_view = (
    filtered.groupby("city", as_index=False)
    .agg(
        orders=("order_id", "count"),
        net_gmv=("net_gmv", "sum"),
        variable_contribution=("variable_contribution_scen_a", "sum"),
    )
)
city_view["variable_per_order"] = (
    city_view["variable_contribution"] / city_view["orders"]
)
city_view = city_view.sort_values("net_gmv", ascending=False)

left, right = st.columns(2)
with left:
    st.plotly_chart(
        grouped_bar_chart(
            city_view,
            "city",
            ["net_gmv"],
            "Net GMV by city",
            ["#58C8A5"],
            currency=True,
            series_labels={"net_gmv": "Net GMV"},
            horizontal=True,
        ),
        width="stretch",
    )
with right:
    st.plotly_chart(
        grouped_bar_chart(
            city_view,
            "city",
            ["variable_per_order"],
            "Variable contribution per order by city",
            ["#83CDAA"],
            currency=True,
            series_labels={
                "variable_per_order": "Variable contribution / order",
            },
            horizontal=True,
        ),
        width="stretch",
    )

section_header(
    "Executive insights",
    "The numbers translate into a clear operating decision.",
)
night_orders = filtered[filtered["hour_band"] == "Night"]
best_city = (
    city_view.iloc[0]["city"] if not city_view.empty else "N/A"
)
if night_orders.empty:
    night_profitability = (
        "No night orders are present in the selected filter scope."
    )
else:
    night_variable = float(
        night_orders["variable_contribution_scen_a"].sum()
        / len(night_orders)
    )
    if fixed_cost is None:
        night_profitability = (
            f"Night Scenario A variable contribution is "
            f"{format_inr(night_variable)} per order before fixed costs. "
            "Shared night-store fixed costs are not allocated to an "
            "experiment arm."
        )
    else:
        night_fixed_cost = float(
            cost_filtered.loc[
                cost_filtered["hour_band"] == "Night",
                "fixed_cost_inr",
            ].sum()
        )
        night_operating = (
            night_orders["variable_contribution_scen_a"].sum()
            - night_fixed_cost
        ) / len(night_orders)
        night_profitability = (
            f"Night Scenario A variable contribution is "
            f"{format_inr(night_variable)} per order before fixed costs. "
            f"After {format_inr_compact(night_fixed_cost)} in night-store "
            f"fixed costs, operating contribution is "
            f"{format_inr(night_operating)} per night order."
        )
insight_card(
    "Main profitability finding",
    night_profitability,
    "amber",
)
insight_card(
    "City signal",
    f"{best_city} has the largest filtered Net GMV. GMV rank alone does not "
    "prove profitability; use contribution and fixed-cost density together.",
    "cyan",
)
insight_card(
    "Experiment signal",
    "Free delivery increased night demand, but the validated combined "
    "Night + Day contribution impact was negative.",
    "purple",
)
finish_page_render()
