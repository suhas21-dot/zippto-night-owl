from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd
import streamlit as st


APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from utils.charts import grouped_bar_chart, line_chart
from utils.data_loader import load_experiment_data
from utils.metrics import (
    cached_experiment_analysis,
    format_inr,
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
    "Experiment Analysis",
    "Intention-to-treat free delivery vs control, with separate demand and financial verdicts.",
)
data = load_experiment_data()
filters = render_global_filters(data, context_only=True)
result = cached_experiment_analysis(data)

st.info(
    "Primary experiment metrics intentionally remain on the fixed 42,000-user "
    "assigned population and 56-day post-launch window. Global filters are "
    "shown for context, but do not change the ITT denominator."
)

row1 = st.columns(4)
row1[0].metric("Treatment users", f"{result.treatment_users:,}")
row1[1].metric("Control users", f"{result.control_users:,}")
row1[2].metric("Night order lift", format_pct(result.lift_pct))
row1[3].metric(
    "Combined contribution difference",
    format_inr(result.combined_contribution_difference_per_user),
)

row2 = st.columns(4)
row2[0].metric(
    "Treatment orders / user",
    f"{result.treatment_orders_per_user:.5f}",
)
row2[1].metric(
    "Control orders / user",
    f"{result.control_orders_per_user:.5f}",
)
row2[2].metric(
    "Treatment conversion",
    format_pct(result.treatment_conversion_rate),
)
row2[3].metric(
    "Control conversion",
    format_pct(result.control_conversion_rate),
)

row3 = st.columns(4)
row3[0].metric(
    "Treatment AOV",
    format_inr(result.treatment_aov),
)
row3[1].metric(
    "Control AOV",
    format_inr(result.control_aov),
)
row3[2].metric(
    "Treatment GMV / user",
    format_inr(result.treatment_gmv_per_user),
)
row3[3].metric(
    "Control GMV / user",
    format_inr(result.control_gmv_per_user),
)

section_header(
    "Demand verdict",
    "The demand response is statistically supported by the assignment-level comparison.",
)
insight_card(
    "Demand verdict: Positive",
    f"Free delivery increased night orders per assigned user to "
    f"{result.treatment_orders_per_user:.5f} versus "
    f"{result.control_orders_per_user:.5f} for control "
    f"(+{format_pct(result.lift_pct)}). "
    f"Welch p-value = {result.p_value:.3e}; 95% CI "
    f"{result.ci_low:.4f} to {result.ci_high:.4f}.",
    "green",
)

section_header(
    "Financial verdict",
    "Higher order volume did not compensate for the waiver and fulfillment cost.",
)
insight_card(
    "Financial verdict: Value-destructive",
    f"Scenario A contribution per assigned user declined by "
    f"{format_inr(abs(result.contribution_difference_per_user))}. "
    f"Combined Night + Day contribution declined by "
    f"{format_inr(abs(result.combined_contribution_difference_per_user))} "
    "per assigned user.",
    "red",
)

comparison = pd.DataFrame(
    {
        "Arm": ["Control", "Free delivery"],
        "Orders per assigned user": [
            result.control_orders_per_user,
            result.treatment_orders_per_user,
        ],
        "Contribution per assigned user": [
            result.control_contribution_per_user,
            result.treatment_contribution_per_user,
        ],
    }
)
left, right = st.columns(2)
with left:
    st.plotly_chart(
        grouped_bar_chart(
            comparison,
            "Arm",
            ["Orders per assigned user"],
            "Night orders per assigned user",
            ["#58C8A5"],
        ),
        width="stretch",
    )
with right:
    st.plotly_chart(
        grouped_bar_chart(
            comparison,
            "Arm",
            ["Contribution per assigned user"],
            "Scenario A contribution per assigned user",
            ["#9695C9"],
            currency=True,
            series_labels={
                "Contribution per assigned user":
                    "Contribution / assigned user",
            },
        ),
        width="stretch",
    )

section_header(
    "Assignment balance and statistical checks",
    "Only verified assignment, balance and test outputs are shown.",
)
balance = pd.DataFrame(
    [
        ["Treatment users", result.treatment_users],
        ["Control users", result.control_users],
        ["Sample ratio mismatch p-value", result.srm_p_value],
        ["City balance p-value", result.city_balance_p_value],
        ["Pre-launch A/A p-value", result.prelaunch_p_value],
    ],
    columns=["Check", "Result"],
)
st.dataframe(balance, hide_index=True, width="stretch")

section_header(
    "Weekly experiment trend",
    "Weekly orders/user and contribution/user show persistence or novelty.",
)
weekly = result.weekly_trends.copy()
weekly_pivot = weekly.pivot(
    index="week_label",
    columns="experiment_group",
    values="orders_per_user",
).reset_index()
available = [
    column for column in ["control", "free_delivery"]
    if column in weekly_pivot.columns
]
if available:
    st.plotly_chart(
        line_chart(
            weekly_pivot,
            "week_label",
            available,
            "Weekly night orders per assigned user",
            ["#9AAAB2", "#58C8A5"],
            series_labels={
                "control": "Control",
                "free_delivery": "Free delivery",
            },
        ),
        width="stretch",
    )

section_header(
    "Economic impact and break-even lift",
    "The simplified break-even lift uses the treatment group's existing "
    "average contribution per order.",
)
econ = pd.DataFrame(
    [
        ["Delivery-fee subsidy", format_inr(result.subsidy_inr)],
        [
            "Incremental goods margin / user",
            format_inr(result.incremental_goods_margin_per_user),
        ],
        [
            "Incremental fulfillment cost / user",
            format_inr(result.incremental_fulfillment_cost_per_user),
        ],
        [
            "Scenario A contribution difference / user",
            format_inr(result.contribution_difference_per_user),
        ],
        [
            "Combined Night + Day difference / user",
            format_inr(result.combined_contribution_difference_per_user),
        ],
        [
            "Required orders / treatment user",
            f"{result.required_orders_per_user:.5f}",
        ],
        [
            "Break-even lift over current treatment",
            format_pct(result.break_even_lift_pct),
        ],
    ],
    columns=["Metric", "Value"],
)
st.dataframe(econ, hide_index=True, width="stretch")
finish_page_render()
