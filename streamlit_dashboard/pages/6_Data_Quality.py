from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd
import streamlit as st


APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from utils.charts import grouped_bar_chart
from utils.data_loader import load_project_data
from utils.metrics import cached_data_quality_metrics
from utils.ui import (
    audit_status_banner,
    finish_page_render,
    insight_card,
    section_header,
    set_page,
)


set_page(
    "Data Quality",
    "Raw-to-clean reconciliation, duplicate classifications and integrity checks.",
)
data = load_project_data()
quality = cached_data_quality_metrics(data)

validation_passed = sum(
    result == "PASS"
    for result in quality["validation"].values()
)
audit_status_banner(
    "Data quality · source reconciliation",
    "Counts use the preserved source and cleaning outputs; page filters do "
    "not change these audit totals.",
    validation_passed,
    len(quality["validation"]),
)

row1 = st.columns(4)
row1[0].metric("Raw order rows", f"{quality['raw_rows']:,.0f}")
row1[1].metric(
    "Cleaned delivered orders",
    f"{quality['cleaned_delivered_orders']:,.0f}",
)
row1[2].metric(
    "Duplicate extra rows",
    f"{quality['raw_duplicate_extra_rows']:,.0f}",
)
row1[3].metric("UTC rows", f"{quality['utc_rows']:,.0f}")

row2 = st.columns(4)
row2[0].metric(
    "Test rows / unique test orders",
    f"{quality['test_rows_excluded']:,.0f} / "
    f"{quality['unique_test_orders']:,.0f}",
)
row2[1].metric(
    "Refund records",
    f"{quality['refund_records']:,.0f}",
)
row2[2].metric(
    "Cancelled rows",
    f"{quality['cancelled_rows']:,.0f}",
)
row2[3].metric(
    "City variants",
    f"{quality['raw_city_variants']} → {quality['canonical_cities']}",
)

section_header(
    "Raw-to-clean reconciliation",
    "The funnel preserves the exact cleaning-stage definitions.",
)
st.caption(
    f"{quality['test_rows_excluded']:,.0f} raw test rows represent "
    f"{quality['unique_test_orders']:,.0f} distinct test-order IDs; the "
    "difference is repeated raw rows, not additional test orders."
)
st.plotly_chart(
    grouped_bar_chart(
        quality["funnel"],
        "Stage",
        ["Count"],
        "Raw-to-clean funnel",
        ["#58C8A5"],
    ),
    width="stretch",
)

section_header(
    "Duplicate classification",
    "Duplicate excess rows are reconciled without double-counting test rows.",
)
duplicate_table = pd.DataFrame(
    [
        ["Exact duplicate excess rows", quality["exact_duplicate_rows"]],
        ["Canonical duplicate excess rows", quality["canonical_duplicate_rows"]],
        ["Non-test duplicate rows removed", quality["non_test_duplicate_rows"]],
        ["Test duplicate extra rows", quality["test_duplicate_extra_rows"]],
        ["Total raw duplicate extra rows", quality["raw_duplicate_extra_rows"]],
    ],
    columns=["Definition", "Count"],
)
st.dataframe(
    duplicate_table,
    hide_index=True,
    width="stretch",
)

section_header(
    "Validation status",
    "PASS/WARNING/FAIL reflects real source and reconciliation checks.",
)
validation_table = pd.DataFrame(
    [
        [name, status]
        for name, status in quality["validation"].items()
    ],
    columns=["Check", "Status"],
)
st.dataframe(
    validation_table,
    hide_index=True,
    width="stretch",
)

insight_card(
    "Duplicate reconciliation",
    f"{quality['non_test_duplicate_rows']:,.0f} non-test duplicate rows "
    f"+ {quality['test_duplicate_extra_rows']:,.0f} test duplicate extras "
    f"= {quality['raw_duplicate_extra_rows']:,.0f} raw duplicate extras.",
    "cyan",
)
insight_card(
    "Timestamp and city standardisation",
    f"{quality['utc_rows']:,.0f} raw UTC rows are converted to IST. "
    f"{quality['raw_city_variants']} raw city variants are mapped to "
    f"{quality['canonical_cities']} canonical cities.",
    "purple",
)
finish_page_render()
