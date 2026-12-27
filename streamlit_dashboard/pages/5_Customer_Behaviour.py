from __future__ import annotations

from pathlib import Path
import sys

import streamlit as st


APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from utils.charts import grouped_bar_chart
from utils.data_loader import apply_global_filters, load_dashboard_data
from utils.metrics import customer_metrics, format_pct
from utils.ui import (
    insight_card,
    finish_page_render,
    render_global_filters,
    section_header,
    set_page,
)


set_page(
    "Customer Behaviour",
    "Frequency, repeat behaviour and Night vs Day customer patterns.",
)
data = load_dashboard_data()
filters = render_global_filters(data)
filtered, _, _ = apply_global_filters(data, filters)

if filtered.empty:
    st.warning("No customers match the selected filters.")
    st.stop()

metrics = customer_metrics(filtered)

row1 = st.columns(4)
row1[0].metric("Unique customers", f"{metrics['unique_customers']:,.0f}")
row1[1].metric("Repeat customers", f"{metrics['repeat_customers']:,.0f}")
row1[2].metric("Repeat rate", format_pct(metrics["repeat_rate"]))
row1[3].metric(
    "Average orders / customer",
    f"{metrics['average_orders_per_customer']:.2f}",
)

row2 = st.columns(4)
row2[0].metric("One-time customers", f"{metrics['one_time_customers']:,.0f}")
row2[1].metric(
    "Night unique customers",
    f"{metrics['night_unique_customers']:,.0f}",
)
row2[2].metric(
    "Night repeat rate",
    format_pct(metrics["night_repeat_rate"]),
)
row2[3].metric(
    "Day repeat rate",
    format_pct(metrics["day_repeat_rate"]),
)

section_header(
    "Customer frequency",
    "Order-frequency distribution for the selected population.",
)
st.plotly_chart(
    grouped_bar_chart(
        metrics["frequency_table"],
        "orders_per_customer",
        ["customers"],
        "Customers by order frequency",
        ["#58C8A5"],
    ),
    width="stretch",
)

section_header(
    "City-wise customer behaviour",
    "Orders/customer and repeat-customer indicators by city.",
)
st.dataframe(
    metrics["city_table"],
    hide_index=True,
    width="stretch",
)

insight_card(
    "Night repeat behaviour",
    f"Among night customers, {format_pct(metrics['night_repeat_rate'])} "
    "placed 2 or more night orders. This supports habitual demand among "
    "customers who try the service.",
    "purple",
)
insight_card(
    "Scope limitation",
    "This page reports observed customer frequency only. It does not infer "
    "cohort retention, lifetime value or causal customer acquisition.",
    "amber",
)
finish_page_render()
