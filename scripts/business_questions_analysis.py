"""
Zippto Night Owl v1.1 — Business Questions Analysis (Q1–Q5)

Computes exact answers, supporting tables, and validation/reconciliation checks
for Questions 1–5 from questions.md using data/processed/ and cross-checking
against reports/04_financial_summary.csv.

Usage:
    python scripts/business_questions_analysis.py
"""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
REPORTS_DIR = ROOT_DIR / "reports"

LAUNCH_TS_IST = pd.Timestamp("2026-09-28 00:00:00+05:30")


def main() -> None:
    orders = pd.read_csv(PROCESSED_DIR / "orders_cleaned.csv", low_memory=False)
    refunds = pd.read_csv(PROCESSED_DIR / "refunds_cleaned.csv", low_memory=False)
    fin_summary = pd.read_csv(REPORTS_DIR / "04_financial_summary.csv")

    orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"])
    deliv = orders[orders["status"] == "DELIVERED"].copy()
    deliv["ist_hour"] = deliv["created_at_ist"].dt.hour
    deliv["segment"] = deliv["ist_hour"].map(lambda h: "Night" if h < 4 else "Day")
    deliv["is_since_launch"] = deliv["created_at_ist"] >= LAUNCH_TS_IST

    # Attach 1:1 linked refund_gmv (negative) without double-counting
    ref_map = dict(zip(refunds["order_id"], refunds["refund_gmv"]))
    deliv["refund_gmv"] = deliv["order_id"].map(ref_map).fillna(0.0)
    deliv["net_gmv"] = deliv["gmv"] + deliv["refund_gmv"]
    deliv["is_on_time"] = deliv["delivered_minutes"] <= deliv["promised_minutes"]
    deliv["is_strictly_lt_promised"] = deliv["delivered_minutes"] < deliv["promised_minutes"]
    deliv["is_eq_promised"] = deliv["delivered_minutes"] == deliv["promised_minutes"]

    sl = deliv[deliv["is_since_launch"]].copy()

    # Q1: Delivered orders after cleaning (all 16 weeks)
    q1_delivered_orders = int(len(deliv))
    q1_unique_order_ids = int(deliv["order_id"].nunique())
    assert q1_delivered_orders == q1_unique_order_ids

    # Q2: Net GMV (GMV minus refunds) by city since launch, ranked
    q2_city = (
        sl.groupby("city", as_index=False)
        .agg(
            delivered_orders=("order_id", "count"),
            gross_gmv=("gmv", "sum"),
            refund_gmv=("refund_gmv", "sum"),
            net_gmv=("net_gmv", "sum"),
        )
        .sort_values("net_gmv", ascending=False)
        .reset_index(drop=True)
    )
    q2_city["rank"] = q2_city.index + 1
    for col in ["gross_gmv", "refund_gmv", "net_gmv"]:
        q2_city[col] = q2_city[col].round(2)

    # Q3: Share of orders since launch that are night orders (%)
    sl_total = int(len(sl))
    sl_night = int((sl["segment"] == "Night").sum())
    sl_day = int((sl["segment"] == "Day").sum())
    assert sl_night + sl_day == sl_total
    q3_night_share_pct = round(sl_night / sl_total * 100, 2)
    q3_day_share_pct = round(sl_day / sl_total * 100, 2)

    # Q4 & Q5: AOV (GMV) and On-time % for Night and Day since launch
    q4_q5 = {}
    for seg in ["Night", "Day", "All"]:
        sub = sl if seg == "All" else sl[sl["segment"] == seg]
        q4_q5[seg] = {
            "delivered_orders": int(len(sub)),
            "aov_gross_gmv": round(float(sub["gmv"].mean()), 2),
            "aov_net_gmv": round(float(sub["net_gmv"].mean()), 2),
            "on_time_pct_le": round(float(sub["is_on_time"].mean() * 100), 2),
            "on_time_count_le": int(sub["is_on_time"].sum()),
            "strictly_lt_pct": round(float(sub["is_strictly_lt_promised"].mean() * 100), 2),
            "eq_promised_count": int(sub["is_eq_promised"].sum()),
            "delivered_minutes_nulls": int(sub["delivered_minutes"].isna().sum()),
        }

    # Reconciliation against 04_financial_summary.csv
    ref_all_16w = fin_summary[
        (fin_summary["period"] == "all_16_weeks")
        & (fin_summary["group_type"] == "Overall")
        & (fin_summary["segment"] == "All")
    ].iloc[0]
    ref_sl_night = fin_summary[
        (fin_summary["period"] == "since_launch")
        & (fin_summary["group_type"] == "Overall")
        & (fin_summary["segment"] == "Night")
    ].iloc[0]
    ref_sl_day = fin_summary[
        (fin_summary["period"] == "since_launch")
        & (fin_summary["group_type"] == "Overall")
        & (fin_summary["segment"] == "Day")
    ].iloc[0]

    assert q1_delivered_orders == int(ref_all_16w["delivered_orders"])
    assert abs(float(q2_city["net_gmv"].sum()) - float(
        fin_summary[
            (fin_summary["period"] == "since_launch")
            & (fin_summary["group_type"] == "Overall")
            & (fin_summary["segment"] == "All")
        ].iloc[0]["net_gmv"]
    )) < 0.05
    assert q4_q5["Night"]["aov_gross_gmv"] == float(ref_sl_night["aov_gross"])
    assert q4_q5["Day"]["aov_gross_gmv"] == float(ref_sl_day["aov_gross"])
    assert q4_q5["Night"]["on_time_pct_le"] == float(ref_sl_night["on_time_pct"])
    assert q4_q5["Day"]["on_time_pct_le"] == float(ref_sl_day["on_time_pct"])

    output = {
        "q1_delivered_orders_all_16_weeks": q1_delivered_orders,
        "q2_net_gmv_by_city_since_launch": q2_city.to_dict(orient="records"),
        "q2_total_net_gmv_since_launch": round(float(q2_city["net_gmv"].sum()), 2),
        "q3_since_launch_orders": {
            "total": sl_total,
            "night": sl_night,
            "day": sl_day,
            "night_share_pct": q3_night_share_pct,
            "day_share_pct": q3_day_share_pct,
        },
        "q4_q5_night_vs_day_since_launch": q4_q5,
        "validations": {
            "q1_unique_order_id_match": True,
            "q2_city_sum_reconciles_to_overall": True,
            "q3_night_plus_day_equals_total": True,
            "q4_q5_reconcile_with_04_financial_summary": True,
            "zero_nulls_in_delivered_minutes": q4_q5["All"]["delivered_minutes_nulls"] == 0,
        },
    }
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
