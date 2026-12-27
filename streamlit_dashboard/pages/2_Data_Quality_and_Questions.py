from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd
import streamlit as st


APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from utils.data_loader import load_project_data
from utils.metrics import format_inr, format_pct, question_answers
from utils.ui import set_page
from utils.validation import validate_all


set_page(
    "Data Quality & 12 Questions",
    "All mandatory business questions, formulas, source datasets and validation status.",
)
data = load_project_data()
answers = question_answers(data)
status = validate_all(data)

st.subheader("Data quality")
quality = pd.DataFrame(
    [
        ["Raw order rows", len(data.raw_orders)],
        ["Test rows excluded", int(data.raw_orders["is_test"].astype(bool).sum())],
        ["Non-test duplicate rows removed", answers["q10"]["non_test_duplicate_rows_removed"]],
        ["Test duplicate extra rows", answers["q10"]["test_duplicate_rows_in_total"]],
        ["Total raw duplicate extra rows", answers["q10"]["total_raw_duplicate_extra_rows"]],
        ["Raw UTC rows", answers["q11"]],
        ["Cleaned delivered orders", answers["q1"]],
    ],
    columns=["Check", "Count"],
)
st.dataframe(quality, hide_index=True, use_container_width=True)

st.subheader("Validation status")
validation_df = pd.DataFrame(
    [{"Question": key, "Status": "PASS" if value else "FAIL"} for key, value in status.items()]
)
st.dataframe(validation_df, hide_index=True, use_container_width=True)

st.subheader("Mandatory answers")

q2 = answers["q2"].copy()
q2["net_gmv"] = q2["net_gmv"].map(format_inr)
q2["gross_gmv"] = q2["gross_gmv"].map(format_inr)
q2["refund_gmv"] = q2["refund_gmv"].map(format_inr)

answer_rows = [
    ("Q1", "Cleaned delivered orders across all 16 weeks", f"{answers['q1']:,.0f}", "Count cleaned DELIVERED rows."),
    ("Q2", "Net GMV by city since launch", q2.to_dict(orient="records"), "GMV + linked negative refund_gmv, grouped and ranked."),
    ("Q3", "Night order share since launch", format_pct(answers["q3"]["night_share_pct"]), "Night orders / since-launch delivered orders."),
    ("Q4", "Night and day average GMV", f"Night {format_inr(answers['q4']['Night'])}; Day {format_inr(answers['q4']['Day'])}", "Mean gross GMV by segment."),
    ("Q5", "Night and day on-time percentage", f"Night {format_pct(answers['q5']['Night'])}; Day {format_pct(answers['q5']['Day'])}", "delivered_minutes <= promised_minutes."),
    ("Q6", "Night and day contribution per order", f"Night variable {format_inr(answers['q6']['Night']['variable_contribution_scen_a_per_order'])}; Night operating {format_inr(answers['q6']['Night']['operating_contribution_scen_a_per_order'])}; Day {format_inr(answers['q6']['Day']['operating_contribution_scen_a_per_order'])}", "Variable contribution before fixed costs; operating/net after full night-store fixed cost."),
    ("Q7", "Most negative night city", answers["q7"].iloc[0]["city"], "City operating contribution per night order, sorted ascending."),
    ("Q8", "Night repeat customer rate", format_pct(answers["q8"]), "Customers with 2+ night orders / customers with 1+ night orders."),
    ("Q9", "Night and day refund rates", f"Night {format_pct(answers['q9']['Night'])}; Day {format_pct(answers['q9']['Day'])}", "Absolute linked refund GMV / gross GMV."),
    ("Q10", "Duplicate rows removed", f"{answers['q10']['non_test_duplicate_rows_removed']:,.0f} non-test; {answers['q10']['total_raw_duplicate_extra_rows']:,.0f} total raw", f"{answers['q10']['non_test_duplicate_rows_removed']:,.0f} non-test + {answers['q10']['test_duplicate_rows_in_total']:,.0f} test duplicate extras = {answers['q10']['total_raw_duplicate_extra_rows']:,.0f} raw extras."),
    ("Q11", "Raw UTC rows", f"{answers['q11']:,.0f}", "Count source_system = legacy_pos / timestamps ending in Z."),
    ("Q12", "Experiment night orders per assigned user", f"Treatment {answers['q12']['treatment_orders_per_user']:.5f}; Control {answers['q12']['control_orders_per_user']:.5f}; Lift {format_pct(answers['q12']['lift_pct'])}", "Night orders / all assigned users, including zero-order users."),
]

answer_table = pd.DataFrame(
    answer_rows,
    columns=["Question", "Original question", "Final answer", "Method"],
)
st.dataframe(answer_table, hide_index=True, use_container_width=True)

st.info(
    "Q6 uses Scenario A as the primary answer. Scenario B deducts 22% of "
    "absolute linked refund GMV and Scenario C deducts 100%."
)
