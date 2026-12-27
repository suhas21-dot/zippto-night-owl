from __future__ import annotations

import re
import logging
import time
from typing import Any

from .data_loader import PROJECT_ROOT
from .metrics import question_answers

logger = logging.getLogger("zippto.performance")


def validate_all(
    data: Any,
    answers: dict[str, Any] | None = None,
) -> dict[str, bool]:
    started = time.perf_counter()
    if answers is None:
        answers = question_answers(data)
    status: dict[str, bool] = {}

    fin = data.financial_summary
    overall_all = fin[
        (fin["period"] == "all_16_weeks")
        & (fin["group_type"] == "Overall")
        & (fin["segment"] == "All")
    ].iloc[0]
    sl_all = fin[
        (fin["period"] == "since_launch")
        & (fin["group_type"] == "Overall")
        & (fin["segment"] == "All")
    ].iloc[0]

    status["Q1"] = answers["q1"] == int(overall_all["delivered_orders"])
    status["Q2"] = abs(
        answers["q2"]["net_gmv"].sum() - float(sl_all["net_gmv"])
    ) < 0.05
    status["Q3"] = abs(
        answers["q3"]["night_share_pct"]
        - data.executive_kpis[
            data.executive_kpis["segment"] == "Night"
        ]["delivered_orders"].iloc[0]
        / data.executive_kpis["delivered_orders"].sum()
        * 100
    ) < 0.01
    status["Q4"] = (
        abs(
            answers["q4"]["Night"]
            - data.executive_kpis[
                data.executive_kpis["segment"] == "Night"
            ]["aov_gross_inr"].iloc[0]
        )
        < 0.01
        and abs(
            answers["q4"]["Day"]
            - data.executive_kpis[
                data.executive_kpis["segment"] == "Day"
            ]["aov_gross_inr"].iloc[0]
        )
        < 0.01
    )
    status["Q5"] = (
        abs(
            answers["q5"]["Night"]
            - data.financial_summary[
                (data.financial_summary["period"] == "since_launch")
                & (data.financial_summary["group_type"] == "Overall")
                & (data.financial_summary["segment"] == "Night")
            ]["on_time_pct"].iloc[0]
        )
        < 0.01
        and abs(
            answers["q5"]["Day"]
            - data.financial_summary[
                (data.financial_summary["period"] == "since_launch")
                & (data.financial_summary["group_type"] == "Overall")
                & (data.financial_summary["segment"] == "Day")
            ]["on_time_pct"].iloc[0]
        )
        < 0.01
    )
    night_fin = fin[
        (fin["period"] == "since_launch")
        & (fin["group_type"] == "Overall")
        & (fin["segment"] == "Night")
    ].iloc[0]
    day_fin = fin[
        (fin["period"] == "since_launch")
        & (fin["group_type"] == "Overall")
        & (fin["segment"] == "Day")
    ].iloc[0]
    status["Q6"] = (
        abs(
            answers["q6"]["Night"]["operating_contribution_scen_a_per_order"]
            - float(night_fin["cm_per_order_scen_a"])
        )
        < 0.01
        and abs(
            answers["q6"]["Day"]["operating_contribution_scen_a_per_order"]
            - float(day_fin["cm_per_order_scen_a"])
        )
        < 0.01
    )
    city_ref = data.city_profitability[
        data.city_profitability["segment"] == "Night"
    ].copy()
    city_ref["operating_per_order"] = (
        city_ref["operating_net_contribution_scen_a_inr"]
        / city_ref["delivered_orders"]
    )
    worst_ref = city_ref.sort_values("operating_per_order").iloc[0]
    status["Q7"] = (
        answers["q7"].iloc[0]["city"] == worst_ref["city"]
        and abs(
            answers["q7"].iloc[0]["operating_per_order"]
            - float(worst_ref["operating_per_order"])
        )
        < 0.01
    )

    report = (
        PROJECT_ROOT / "reports" / "08_business_questions_q6_q9.md"
    ).read_text(encoding="utf-8")
    report_q8 = float(
        re.search(
            r"\*\*Overall\*\*.*?\*\*(\d+\.\d+)%\*\*",
            report,
            re.S,
        ).group(1)
    )
    status["Q8"] = abs(answers["q8"] - report_q8) < 0.01

    status["Q9"] = (
        abs(
            answers["q9"]["Night"]
            - data.executive_kpis[
                data.executive_kpis["segment"] == "Night"
            ]["refund_rate_pct"].iloc[0]
        )
        < 0.01
        and abs(
            answers["q9"]["Day"]
            - data.executive_kpis[
                data.executive_kpis["segment"] == "Day"
            ]["refund_rate_pct"].iloc[0]
        )
        < 0.01
    )
    raw_total_duplicates = int(
        data.raw_orders.duplicated(
            subset=["order_id", "status"], keep="first"
        ).sum()
    )
    test_mask = data.raw_orders["is_test"].astype(bool)
    test_duplicates = int(
        data.raw_orders.loc[test_mask]
        .duplicated(subset=["order_id", "status"], keep="first")
        .sum()
    )
    status["Q10"] = (
        answers["q10"]["non_test_duplicate_rows_removed"]
        == len(data.duplicate_log)
        and answers["q10"]["test_duplicate_rows_in_total"] == test_duplicates
        and answers["q10"]["total_raw_duplicate_extra_rows"]
        == raw_total_duplicates
        and len(data.duplicate_log) + test_duplicates == raw_total_duplicates
    )
    status["Q11"] = (
        answers["q11"]
        == int(data.raw_orders["created_at"].str.endswith("Z").sum())
    )
    status["Q12"] = (
        abs(
            answers["q12"]["treatment_orders_per_user"]
            - data.experiment_summary[
                data.experiment_summary["experiment_group"]
                == "free_delivery"
            ]["orders_per_assigned_user"].iloc[0]
        )
        < 0.00001
        and abs(
            answers["q12"]["control_orders_per_user"]
            - data.experiment_summary[
                data.experiment_summary["experiment_group"] == "control"
            ]["orders_per_assigned_user"].iloc[0]
        )
        < 0.00001
    )

    logger.info(
        "performance.calculation name=validate_all seconds=%.3f",
        time.perf_counter() - started,
    )
    return status
