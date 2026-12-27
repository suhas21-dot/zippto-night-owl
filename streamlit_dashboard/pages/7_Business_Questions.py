from __future__ import annotations

from html import escape as html_escape
from pathlib import Path
import sys

import streamlit as st


APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from utils.data_loader import load_project_data
from utils.metrics import cached_question_answers, format_inr, format_pct
from utils.ui import audit_status_banner, finish_page_render, set_page
from utils.validation import validate_all


set_page(
    "Business Questions",
    "All 12 mandatory questions, validated answers and evidence references.",
)
data = load_project_data()
answers = cached_question_answers(data)
status = validate_all(data, answers)

checks_passed = sum(bool(result) for result in status.values())
audit_status_banner(
    "M3 · Official business question set",
    "Question-specific definitions and time scopes are preserved from "
    "questions.md; this audit page is intentionally independent of dashboard filters.",
    checks_passed,
    len(status),
)

q2_text = "; ".join(
    f"{row['rank']}. {row['city']} {format_inr(row['net_gmv'])}"
    for _, row in answers["q2"].iterrows()
)

questions = [
    (
        "Q1",
        "How many delivered orders are there after cleaning across all 16 weeks?",
        f"{answers['q1']:,.0f}",
        "Count cleaned DELIVERED rows.",
        "reports/07_business_questions_q1_q5.md",
    ),
    (
        "Q2",
        "What is net GMV by city since launch? Rank cities.",
        q2_text,
        "GMV + linked negative refund_gmv, grouped by city and ranked.",
        "reports/07_business_questions_q1_q5.md",
    ),
    (
        "Q3",
        "What share of orders since launch are night orders?",
        format_pct(answers["q3"]["night_share_pct"]),
        "Night orders / since-launch delivered orders.",
        "reports/07_business_questions_q1_q5.md",
    ),
    (
        "Q4",
        "What is the average GMV of night and day orders since launch?",
        f"Night {format_inr(answers['q4']['Night'])}; "
        f"Day {format_inr(answers['q4']['Day'])}",
        "Mean gross GMV by hour band.",
        "reports/07_business_questions_q1_q5.md",
    ),
    (
        "Q5",
        "What is the on-time percentage for night and day orders?",
        f"Night {format_pct(answers['q5']['Night'])}; "
        f"Day {format_pct(answers['q5']['Day'])}",
        "delivered_minutes <= promised_minutes.",
        "reports/07_business_questions_q1_q5.md",
    ),
    (
        "Q6",
        "What is contribution margin per order for night and day, including fixed costs?",
        f"Night variable {format_inr(answers['q6']['Night']['variable_contribution_scen_a_per_order'])}; "
        f"Night operating {format_inr(answers['q6']['Night']['operating_contribution_scen_a_per_order'])}; "
        f"Day {format_inr(answers['q6']['Day']['operating_contribution_scen_a_per_order'])}",
        "Scenario A variable contribution before fixed cost; operating/net after full fixed cost.",
        "reports/08_business_questions_q6_q9.md",
    ),
    (
        "Q7",
        "Which city has the most negative night contribution per order?",
        answers["q7"].iloc[0]["city"],
        "City operating contribution per night order, sorted ascending.",
        "reports/08_business_questions_q6_q9.md",
    ),
    (
        "Q8",
        "What is the night repeat rate?",
        format_pct(answers["q8"]),
        "Customers with 2+ night orders / customers with 1+ night orders.",
        "reports/08_business_questions_q6_q9.md",
    ),
    (
        "Q9",
        "What is the refund rate for night and day orders?",
        f"Night {format_pct(answers['q9']['Night'])}; "
        f"Day {format_pct(answers['q9']['Day'])}",
        "Absolute linked refund GMV / gross GMV.",
        "reports/08_business_questions_q6_q9.md",
    ),
    (
        "Q10",
        "How many duplicate order rows were removed?",
        f"{answers['q10']['non_test_duplicate_rows_removed']:,.0f} non-test; "
        f"{answers['q10']['total_raw_duplicate_extra_rows']:,.0f} raw total",
        "3,685 non-test + 17 test duplicate extras = 3,702 raw extras.",
        "reports/09_business_questions_q10_q12.md",
    ),
    (
        "Q11",
        "How many raw rows have UTC timestamps?",
        f"{answers['q11']:,.0f}",
        "Count source_system = legacy_pos / timestamps ending in Z.",
        "reports/09_business_questions_q10_q12.md",
    ),
    (
        "Q12",
        "What are night orders per assigned user for free delivery vs control?",
        f"Treatment {answers['q12']['treatment_orders_per_user']:.5f}; "
        f"Control {answers['q12']['control_orders_per_user']:.5f}; "
        f"Lift {format_pct(answers['q12']['lift_pct'])}",
        "Night orders / all assigned users, including zero-order users.",
        "reports/09_business_questions_q10_q12.md",
    ),
]

for number, original, answer, method, reference in questions:
    passed = bool(status[number])
    pill_class = "zippto-status-pill" if passed else "zippto-status-pill fail"
    validation_label = "PASS · VALIDATED" if passed else "REVIEW REQUIRED"
    with st.expander(f"{number} · {original}", expanded=number == "Q1"):
        st.markdown(
            f'<span class="{pill_class}">{validation_label}</span>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f"""
            <div class="zippto-answer-card">
                <div class="zippto-answer-label">Answer</div>
                <div class="zippto-answer-value">{html_escape(answer)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(f"**Calculation:** {method}")
        st.markdown(f"**Evidence:** `{reference}`")
        st.markdown(f"**Validation:** {'PASS' if passed else 'FAIL'}")
finish_page_render()
