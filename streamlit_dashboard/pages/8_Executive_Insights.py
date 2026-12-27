from __future__ import annotations

from pathlib import Path
import sys

import streamlit as st


APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from utils.data_loader import (
    PROJECT_ROOT,
    apply_global_filters,
    load_project_data,
)
from utils.metrics import (
    dashboard_kpis,
    cached_experiment_analysis,
    cached_question_answers,
    format_inr,
    format_inr_compact,
    format_pct,
)
from utils.ui import (
    finish_page_render,
    insight_card,
    render_global_filters,
    section_header,
    set_page,
)


set_page(
    "Executive Insights",
    "CFO decision synthesis: evidence, risks, opportunities and required actions.",
)
data = load_project_data()
filters = render_global_filters(data)
filtered, _, fixed_cost = apply_global_filters(data, filters)
kpis = dashboard_kpis(filtered, fixed_cost)
answers = cached_question_answers(data)
experiment = cached_experiment_analysis(data)

st.markdown(
    """
    <div class="zippto-card zippto-hero">
        <div class="zippto-kicker">CFO DECISION</div>
        <h2>MODIFY THE NIGHT SERVICE</h2>
        <p>Preserve late-night demand, stop blanket free delivery and remove
        low-density fixed-cost exposure. Continue only where incremental
        contribution and store-night density are credible.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

section_header(
    "Financial problem",
    "The selected view shows scale, variable economics and fixed-cost burden.",
)
row1 = st.columns(4)
row1[0].metric("Orders", f"{kpis['orders']:,.0f}")
row1[1].metric(
    "Net GMV",
    format_inr_compact(kpis["net_gmv"]),
    help=f"Exact amount: {format_inr(kpis['net_gmv'])}",
)
contribution_scope = (
    "Blended" if filters["hour_band"] == "All"
    else filters["hour_band"]
)
scope_description = (
    "Day + Night orders"
    if filters["hour_band"] == "All"
    else f"{filters['hour_band']} orders"
)
row1[2].metric(
    f"{contribution_scope} variable / order",
    format_inr(kpis["variable_contribution_per_order"]),
    help=(
        f"Scenario A average for selected {scope_description} in the "
        f"{filters['analysis_period']} period, before fixed costs."
    ),
)
row1[3].metric(
    f"{contribution_scope} operating / order",
    format_inr(kpis["operating_contribution_per_order"])
    if kpis["operating_contribution_per_order"] is not None
    else "N/A",
    help=(
        f"Scenario A average for selected {scope_description} in the "
        f"{filters['analysis_period']} period, after "
        "applicable fixed costs. Shared night-store costs are not allocated "
        "to an experiment arm."
    ),
)
st.caption(
    f"Per-order financial KPIs are {scope_description.lower()} averages "
    f"for the selected {filters['analysis_period']} filter scope; they are "
    "not night-only unless Time band is set to Night."
)

section_header(
    "Evidence synthesis",
    "Three validated findings support a modify-not-blanket-continue decision.",
)
insight_card(
    "Night demand is meaningful",
    f"{answers['q3']['night_orders']:,.0f} night orders and "
    f"{format_pct(answers['q3']['night_share_pct'])} night share "
    "show real late-night demand.",
    "cyan",
)
insight_card(
    "Fixed-cost under-absorption drives the loss",
    f"Night variable contribution is "
    f"{format_inr(answers['q6']['Night']['variable_contribution_scen_a_per_order'])}"
    " per order, but operating/net contribution is "
    f"{format_inr(answers['q6']['Night']['operating_contribution_scen_a_per_order'])}"
    " per order after fixed costs.",
    "amber",
)
insight_card(
    "Free delivery increases volume but worsens economics",
    f"Night order lift was {format_pct(experiment.lift_pct)}, while "
    f"combined Night + Day contribution declined "
    f"{format_inr(abs(experiment.combined_contribution_difference_per_user))}"
    " per assigned user.",
    "red",
)

section_header(
    "Operational risks",
    "The decision must be implemented with operational gates.",
)
st.markdown(
    """
    - Fixed-cost exposure remains high at low store-night density.
    - Blanket fee waivers can leak subsidy to users who would have ordered.
    - City and store economics differ materially.
    - Consolidation can affect service quality and customer access.
    - Demand response may not persist without a targeted promotion.
    """
)

section_header(
    "Recommended actions",
    "Use contribution gates, density pilots and monitored expansion.",
)
st.markdown(
    """
    1. Pause unrestricted free delivery.
    2. Test targeted eligibility or a capped subsidy.
    3. Continue night operations only in stores with a credible route to
       break-even density.
    4. Track variable contribution, operating/net contribution, store-night
       density and experiment impact together.
    5. Approve expansion only when incremental contribution remains positive.
    """
)

memo_path = PROJECT_ROOT / "reports" / "12_cfo_decision_memo.md"
if memo_path.exists():
    st.download_button(
        "Download CFO decision memo",
        memo_path.read_text(encoding="utf-8"),
        file_name="12_cfo_decision_memo.md",
        mime="text/markdown",
    )
finish_page_render()
