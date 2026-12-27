from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd
import streamlit as st


APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from utils.charts import grouped_bar_chart, waterfall_chart
from utils.data_loader import apply_global_filters, load_dashboard_data
from utils.metrics import format_inr, format_inr_compact
from utils.ui import (
    insight_card,
    finish_page_render,
    render_global_filters,
    section_header,
    set_page,
)


set_page(
    "Unit Economics",
    "Variable contribution, fixed-cost absorption and scenario sensitivity.",
)
data = load_dashboard_data()
filters = render_global_filters(data)
filtered, cost_filtered, fixed_cost = apply_global_filters(data, filters)

if filtered.empty:
    st.warning("No orders match the selected filters.")
    st.stop()

gross_margin = float(
    (
        data.cost_sheet["gross_margin_on_goods"]
        * (filtered["gmv"] - filtered["discount"])
    ).sum()
)
delivery_fee = float(filtered["delivery_fee"].sum())
rider_cost = float(filtered["rider_cost"].sum())
packaging_cost = float(filtered["packaging_cost"].sum())
variable_contribution_a = float(
    filtered["variable_contribution_scen_a"].sum()
)
variable_contribution_b = float(
    filtered["variable_contribution_scen_b"].sum()
)
variable_contribution_c = float(
    filtered["variable_contribution_scen_c"].sum()
)

if fixed_cost is None:
    operating_a = operating_b = operating_c = None
else:
    operating_a = variable_contribution_a - fixed_cost
    operating_b = variable_contribution_b - fixed_cost
    operating_c = variable_contribution_c - fixed_cost

col1, col2, col3, col4 = st.columns(4)
col1.metric("Gross margin on goods", format_inr(gross_margin))
col2.metric("Delivery fee income", format_inr(delivery_fee))
col3.metric("Rider cost", format_inr(rider_cost))
col4.metric("Packaging cost", format_inr(packaging_cost))

scenario_table = pd.DataFrame(
    [
        ["A", variable_contribution_a, operating_a],
        ["B", variable_contribution_b, operating_b],
        ["C", variable_contribution_c, operating_c],
    ],
    columns=[
        "Scenario",
        "Variable contribution",
        "Operating contribution after fixed costs",
    ],
)
per_order_scope = (
    "Blended Day + Night"
    if filters["hour_band"] == "All"
    else f"{filters['hour_band']}-only"
)
scenario_table["Variable / order"] = (
    scenario_table["Variable contribution"] / len(filtered)
)
scenario_table["Operating / order"] = scenario_table[
    "Operating contribution after fixed costs"
].map(
    lambda value: value / len(filtered) if pd.notna(value) else None
)
scenario_display = scenario_table.rename(
    columns={
        "Variable / order": f"Variable / order · {per_order_scope}",
        "Operating / order": f"Operating / order · {per_order_scope}",
    }
).copy()
for column in (
    "Variable contribution",
    "Operating contribution after fixed costs",
):
    scenario_display[column] = scenario_display[column].map(
        lambda value: (
            format_inr_compact(value) if pd.notna(value) else "N/A"
        )
    )
for column in (
    f"Variable / order · {per_order_scope}",
    f"Operating / order · {per_order_scope}",
):
    scenario_display[column] = scenario_display[column].map(
        lambda value: format_inr(value) if pd.notna(value) else "N/A"
    )

section_header(
    "Contribution scenarios",
    "Scenario A follows the literal cost sheet. Scenario B adjusts 22% "
    "goods margin for refunds. Scenario C deducts 100% of refund GMV. "
    f"Per-order values use the {per_order_scope} selected population in the "
    f"{filters['analysis_period']} period.",
)
st.dataframe(
    scenario_display,
    hide_index=True,
    width="stretch",
)

if operating_a is not None:
    st.plotly_chart(
        waterfall_chart(
            [
                "Gross margin",
                "Delivery fee",
                "Rider cost",
                "Packaging",
                "Night fixed cost",
                "Operating/net",
            ],
            [
                gross_margin,
                delivery_fee,
                -rider_cost,
                -packaging_cost,
                -float(fixed_cost),
                operating_a,
            ],
            "Scenario A contribution waterfall",
        ),
        width="stretch",
    )
else:
    st.caption(
        "Shared fixed costs are intentionally not allocated when an "
        "experiment-group filter is selected."
    )

section_header(
    "Night vs Day contribution",
    "Variable contribution is positive before fixed costs; operating/net "
    "contribution applies the full night-store fixed cost.",
)
segment_view = (
    filtered.groupby("hour_band", as_index=False)
    .agg(
        orders=("order_id", "count"),
        variable_contribution=("variable_contribution_scen_a", "sum"),
    )
)
segment_view["variable_per_order"] = (
    segment_view["variable_contribution"] / segment_view["orders"]
)
segment_series = ["variable_per_order"]
segment_labels = {
    "variable_per_order": "Variable contribution / order",
}
if fixed_cost is not None:
    night_fixed_cost = float(
        cost_filtered.loc[
            cost_filtered["hour_band"] == "Night",
            "fixed_cost_inr",
        ].sum()
    )
    segment_view["fixed_cost"] = segment_view["hour_band"].map(
        lambda band: night_fixed_cost if band == "Night" else 0.0
    )
    segment_view["operating_per_order"] = (
        segment_view["variable_contribution"] - segment_view["fixed_cost"]
    ) / segment_view["orders"]
    segment_series.append("operating_per_order")
    segment_labels["operating_per_order"] = (
        "Operating contribution / order"
    )

segment_display = segment_view[
    ["hour_band", "orders", "variable_per_order"]
    + (["operating_per_order"] if fixed_cost is not None else [])
].rename(
    columns={
        "hour_band": "Time band",
        "orders": "Delivered orders",
        "variable_per_order": "Variable contribution / order",
        "operating_per_order": "Operating contribution / order",
    }
)
for column in (
    "Variable contribution / order",
    "Operating contribution / order",
):
    if column in segment_display:
        segment_display[column] = segment_display[column].map(format_inr)
st.dataframe(segment_display, hide_index=True, width="stretch")
st.plotly_chart(
    grouped_bar_chart(
        segment_view,
        "hour_band",
        segment_series,
        "Scenario A contribution per order by time band",
        ["#58C8A5"],
        currency=True,
        series_labels=segment_labels,
    ),
    width="stretch",
)

section_header(
    "Store-night fixed-cost allocation",
    "Fixed costs are allocated across the full night-store calendar.",
)
if filters["experiment_group"] == "All":
    night_cost = cost_filtered[
        cost_filtered["hour_band"] == "Night"
    ]
    store_cost = (
        night_cost.groupby("store_id", as_index=False)
        .agg(
            fixed_cost=("fixed_cost_inr", "sum"),
            store_nights=("store_night_key", "nunique"),
        )
    )
    store_orders = (
        filtered[
            filtered["hour_band"] == "Night"
        ].groupby("store_id", as_index=False)
        .agg(orders=("order_id", "count"))
    )
    store_view = store_cost.merge(
        store_orders,
        on="store_id",
        how="left",
    )
    store_view["orders"] = store_view["orders"].fillna(0)
    store_view["orders_per_store_night"] = (
        store_view["orders"] / store_view["store_nights"]
    )
    store_view["fixed_cost_per_store_night"] = (
        store_view["fixed_cost"] / store_view["store_nights"]
    )
    st.dataframe(
        store_view.sort_values("orders_per_store_night", ascending=False),
        hide_index=True,
        width="stretch",
    )
else:
    st.caption(
        "Store-night fixed-cost allocation is intentionally hidden for "
        "experiment-group filtered views."
    )

section_header(
    "Post-launch store-night break-even",
    "Validated 56-day post-launch store benchmarks; this comparison is "
    "independent of the global date and segment filters.",
)
store_benchmark = data.store_performance[
    data.store_performance["segment"] == "Night"
].sort_values(
    "gap_to_break_even_orders_per_store_night_scen_a"
).copy()
st.plotly_chart(
    grouped_bar_chart(
        store_benchmark,
        "store_id",
        [
            "orders_per_store_night",
            "approx_break_even_orders_per_store_night_scen_a",
        ],
        "Actual night orders per store-night vs Scenario A break-even",
        ["#83CDAA", "#E8877D"],
        series_labels={
            "orders_per_store_night": "Actual orders / store-night",
            "approx_break_even_orders_per_store_night_scen_a":
                "Break-even orders / store-night",
        },
        horizontal=True,
    ),
    width="stretch",
)
st.caption(
    f"Across {len(store_benchmark)} night-enabled stores, actual volume "
    f"averages {store_benchmark['orders_per_store_night'].mean():.2f} "
    "orders/store-night versus a mean Scenario A break-even of "
    f"{store_benchmark['approx_break_even_orders_per_store_night_scen_a'].mean():.2f}. "
    "The calculation uses the existing store performance output."
)

insight_card(
    "Why positive variable contribution is not sufficient",
    "Night orders contribute positively before fixed costs, but the fixed "
    "night-store burden exceeds the contribution generated at current "
    "store-night density.",
    "amber",
)
finish_page_render()
