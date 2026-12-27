from __future__ import annotations

from pathlib import Path
import sys

import plotly.graph_objects as go
import streamlit as st


APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from utils.data_loader import load_project_data
from utils.metrics import format_inr
from utils.ui import plot_layout, set_page


set_page(
    "Night-Time Profitability",
    "City/store economics, fixed-cost burden, scenarios and break-even density.",
)
data = load_project_data()

city = data.city_profitability[
    data.city_profitability["segment"] == "Night"
].copy()
city["operating_per_order"] = (
    city["operating_net_contribution_scen_a_inr"]
    / city["delivered_orders"]
)

col1, col2, col3 = st.columns(3)
col1.metric("Night orders", f"{int(city['delivered_orders'].sum()):,.0f}")
col2.metric(
    "Night fixed cost",
    format_inr(float(city["night_store_fixed_cost_inr"].sum())),
)
col3.metric(
    "Night operating/net",
    format_inr(float(city["operating_net_contribution_scen_a_inr"].sum())),
)

fig = go.Figure()
fig.add_bar(
    x=city["city"],
    y=city["operating_per_order"],
    marker_color=[
        "#EF6B73" if value < 0 else "#2DD4BF"
        for value in city["operating_per_order"]
    ],
    text=city["operating_per_order"],
    texttemplate="₹%{text:,.2f}",
)
fig.update_layout(**plot_layout("Night operating/net contribution per order"))
st.plotly_chart(fig, use_container_width=True)

scenario = data.executive_kpis[
    data.executive_kpis["segment"] == "Night"
].iloc[0]
scenario_df = {
    "Scenario": ["A", "B", "C"],
    "Operating/net": [
        scenario["operating_net_contribution_scen_a_inr"],
        scenario["operating_net_contribution_scen_b_inr"],
        scenario["operating_net_contribution_scen_c_inr"],
    ],
}
fig = go.Figure(
    go.Bar(
        x=scenario_df["Scenario"],
        y=scenario_df["Operating/net"],
        marker_color=["#26C6DA", "#F4C95D", "#EF6B73"],
        text=[format_inr(value) for value in scenario_df["Operating/net"]],
        textposition="outside",
    )
)
fig.update_layout(**plot_layout("Night operating/net contribution by scenario"))
st.plotly_chart(fig, use_container_width=True)

store = data.store_performance.copy()
store["operating_per_order"] = (
    store["operating_net_contribution_scen_a_inr"]
    / store["delivered_orders"]
)
store = store.sort_values("operating_per_order")

fig = go.Figure(
    go.Bar(
        x=store["store_id"],
        y=store["operating_per_order"],
        marker_color=[
            "#2DD4BF"
            if status == "At/above break-even"
            else "#EF6B73"
            for status in store["break_even_status_scen_a"]
        ],
        text=store["operating_per_order"],
        texttemplate="₹%{text:,.2f}",
    )
)
fig.update_layout(**plot_layout("Store operating/net contribution per order"))
st.plotly_chart(fig, use_container_width=True)

st.caption(
    "Night fixed cost is allocated across the full 16-store × 56-night "
    "calendar, including store-nights with zero orders."
)
