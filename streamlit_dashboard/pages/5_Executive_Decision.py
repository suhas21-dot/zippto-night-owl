from __future__ import annotations

from pathlib import Path
import sys

import streamlit as st


APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from utils.data_loader import load_project_data
from utils.data_loader import PROJECT_ROOT
from utils.metrics import experiment_analysis, format_inr, format_pct, question_answers
from utils.ui import set_page


set_page(
    "Executive Decision",
    "CFO decision, evidence, risks and recommended management action.",
)
data = load_project_data()
answers = question_answers(data)
experiment = experiment_analysis(data)

night_orders = answers["q3"]["night_orders"]
night_aov = answers["q4"]["Night"]
night_variable = answers["q6"]["Night"]["variable_contribution_scen_a_per_order"]
night_operating = answers["q6"]["Night"]["operating_contribution_scen_a_per_order"]
night_store_nights = int(
    data.cost_fact[
        data.cost_fact["hour_band"] == "Night"
    ]["store_night_key"].nunique()
)
average_orders_store_night = night_orders / night_store_nights
break_even_orders_store_night = (
    data.cost_sheet["night_store_cost_per_store_per_night_inr"]
    / night_variable
)

st.markdown(
    """
    <div class="zippto-card">
    <h2>Recommendation: Modify, do not blanket-continue</h2>
    <p>Preserve late-night demand, but stop unrestricted free delivery and
    low-density fixed-cost exposure. Continue only where store-night density
    and incremental contribution are credible.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.subheader("Three strongest evidence points")
st.markdown(
    f"""
    1. **Night demand is meaningful but operating-loss negative.**  
       {night_orders:,.0f} night orders, AOV
       {format_inr(night_aov)}. Night variable contribution is
       {format_inr(night_variable)}
       per order, but operating/net contribution is
       {format_inr(night_operating)}
       per order after fixed costs.

    2. **The loss is a density problem.**  
       Night average volume is {average_orders_store_night:.2f}
       orders/store-night versus an approximate
       {break_even_orders_store_night:.1f}-order break-even threshold.

    3. **Free delivery increases volume but worsens economics.**  
       Night orders/user rose {format_pct(experiment.lift_pct)}, while the
       combined Night + Day contribution difference was
       {format_inr(experiment.combined_contribution_difference_per_user)}
       per assigned user.
    """
)

st.subheader("Management actions")
st.markdown(
    """
    1. Pause blanket free delivery and test targeted eligibility or a capped subsidy.
    2. Run a store-density pilot and consolidate or stagger low-density stores.
    3. Approve expansion only when incremental contribution remains positive.
    """
)

memo_path = PROJECT_ROOT / "reports" / "12_cfo_decision_memo.md"
if memo_path.exists():
    memo_text = memo_path.read_text(encoding="utf-8")
    st.download_button(
        "Download CFO memo",
        memo_text,
        file_name="12_cfo_decision_memo.md",
        mime="text/markdown",
    )
