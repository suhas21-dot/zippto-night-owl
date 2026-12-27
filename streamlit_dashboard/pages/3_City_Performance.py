from __future__ import annotations

from pathlib import Path
import sys

import streamlit as st


APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from utils.charts import grouped_bar_chart
from utils.data_loader import apply_global_filters, load_dashboard_data
from utils.metrics import format_inr
from utils.ui import (
    insight_card,
    finish_page_render,
    render_global_filters,
    section_header,
    set_page,
)


set_page(
    "City Performance",
    "City scorecards, rankings and store-level operating performance.",
)
data = load_dashboard_data()
filters = render_global_filters(data)
filtered, _, _ = apply_global_filters(data, filters)

city_summary = (
    filtered.groupby("city", as_index=False)
    .agg(
        orders=("order_id", "count"),
        gross_gmv=("gmv", "sum"),
        net_gmv=("net_gmv", "sum"),
        variable_contribution=("variable_contribution_scen_a", "sum"),
        on_time=("is_on_time", "mean"),
        refund_gmv=("refund_gmv", "sum"),
    )
)
city_summary["aov"] = city_summary["gross_gmv"] / city_summary["orders"]
city_summary["variable_per_order"] = (
    city_summary["variable_contribution"] / city_summary["orders"]
)
city_summary["on_time_pct"] = city_summary["on_time"] * 100
city_summary["refund_rate"] = (
    city_summary["refund_gmv"].abs() / city_summary["gross_gmv"] * 100
)
city_summary = city_summary.sort_values("net_gmv", ascending=False)

if city_summary.empty:
    st.warning("No city data matches the selected filters.")
    st.stop()

section_header(
    "City scorecards",
    "Validated filtered order facts; contribution is variable before fixed cost.",
)
scorecard_columns = st.columns(len(city_summary))
for column, (_, row) in zip(scorecard_columns, city_summary.iterrows()):
    with column:
        st.markdown(
            f"""
            <div class="zippto-card">
                <div class="zippto-kicker">{row['city'].upper()}</div>
                <h3>{format_inr(row['net_gmv'])}</h3>
                <p>Net GMV · {int(row['orders']):,.0f} orders</p>
                <p>AOV {format_inr(row['aov'])}</p>
                <p>Variable / order {format_inr(row['variable_per_order'])}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

left, right = st.columns(2)
with left:
    st.plotly_chart(
        grouped_bar_chart(
            city_summary,
            "city",
            ["net_gmv"],
            "Net GMV ranking",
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
            city_summary,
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
    "Night city profitability",
    "Operating/net contribution uses city fixed-cost allocation.",
)
night_city = data.city_profitability[
    data.city_profitability["segment"] == "Night"
].copy()
night_city["operating_per_order"] = (
    night_city["operating_net_contribution_scen_a_inr"]
    / night_city["delivered_orders"]
)
night_city = night_city.sort_values("operating_per_order")
st.plotly_chart(
    grouped_bar_chart(
        night_city,
        "city",
        ["operating_per_order"],
        "Night operating/net contribution per order",
        ["#E8877D"],
        currency=True,
        series_labels={
            "operating_per_order": "Operating contribution / order",
        },
        horizontal=True,
    ),
    width="stretch",
)

store = data.store_performance.copy()
store["operating_per_order"] = (
    store["operating_net_contribution_scen_a_inr"]
    / store["delivered_orders"]
)
store = store.sort_values("operating_per_order", ascending=False)
st.dataframe(
    store[
        [
            "store_id",
            "city",
            "delivered_orders",
            "orders_per_store_night",
            "variable_contribution_scen_a_per_order_inr",
            "operating_per_order",
            "break_even_status_scen_a",
        ]
    ],
    hide_index=True,
    width="stretch",
)

best = city_summary.iloc[0]
weakest = night_city.iloc[0]
insight_card(
    "Largest Net GMV city",
    f"{best['city']} leads the current filtered Net GMV view. "
    "This is a scale signal, not a profitability verdict.",
    "cyan",
)
insight_card(
    "Weakest night city",
    f"{weakest['city']} has the lowest night operating/net contribution "
    f"per order at {format_inr(weakest['operating_per_order'])}.",
    "red",
)
finish_page_render()
