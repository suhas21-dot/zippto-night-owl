from __future__ import annotations

from dataclasses import dataclass
import logging
import time
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st
from scipy.stats import chi2_contingency, chisquare, t as student_t, ttest_ind

from .data_loader import project_data_signature


LAUNCH_TS = pd.Timestamp("2026-09-28 00:00:00+05:30")
logger = logging.getLogger("zippto.performance")


@dataclass
class ExperimentResult:
    treatment_users: int
    control_users: int
    treatment_orders: int
    control_orders: int
    treatment_orders_per_user: float
    control_orders_per_user: float
    lift_pct: float
    difference: float
    ci_low: float
    ci_high: float
    p_value: float
    treatment_contribution_per_user: float
    control_contribution_per_user: float
    contribution_difference_per_user: float
    combined_contribution_difference_per_user: float
    subsidy_inr: float
    incremental_goods_margin_per_user: float
    incremental_fulfillment_cost_per_user: float
    treatment_converted_users: int
    control_converted_users: int
    treatment_conversion_rate: float
    control_conversion_rate: float
    treatment_aov: float
    control_aov: float
    treatment_gmv_per_user: float
    control_gmv_per_user: float
    required_orders_per_user: float
    break_even_lift_pct: float
    srm_p_value: float
    city_balance_p_value: float
    prelaunch_p_value: float
    weekly_trends: pd.DataFrame


def format_indian_number(value: float, decimals: int = 2) -> str:
    sign = "-" if value < 0 else ""
    value = abs(float(value))
    integer, fraction = f"{value:.{decimals}f}".split(".")
    if len(integer) <= 3:
        formatted = integer
    else:
        last_three = integer[-3:]
        leading = integer[:-3]
        parts = []
        while len(leading) > 2:
            parts.append(leading[-2:])
            leading = leading[:-2]
        if leading:
            parts.append(leading)
        formatted = ",".join(reversed(parts)) + "," + last_three
    if decimals:
        formatted += "." + fraction
    return sign + formatted


def format_inr(value: float) -> str:
    formatted = format_indian_number(value, 2)
    if formatted.startswith("-"):
        return f"-₹{formatted[1:]}"
    return f"₹{formatted}"


def format_inr_compact(value: float, decimals: int = 2) -> str:
    value = float(value)
    sign = "-" if value < 0 else ""
    magnitude = abs(value)
    if magnitude >= 10_000_000:
        magnitude /= 10_000_000
        suffix = " Cr"
    elif magnitude >= 100_000:
        magnitude /= 100_000
        suffix = " L"
    else:
        suffix = ""
    return f"{sign}₹{format_indian_number(magnitude, decimals)}{suffix}"


def format_pct(value: float, decimals: int = 2) -> str:
    return f"{value:.{decimals}f}%"


def _delivered_with_refunds(data: Any) -> pd.DataFrame:
    cleaned = data.cleaned_orders
    delivered = cleaned.loc[
        cleaned["status"] == "DELIVERED",
        [
            "order_id",
            "customer_id",
            "city",
            "created_at_ist",
            "gmv",
            "delivered_minutes",
            "promised_minutes",
        ],
    ].copy()
    refund_map = data.refunds.groupby("order_id")["refund_gmv"].sum()
    delivered["refund_gmv"] = (
        delivered["order_id"].map(refund_map).fillna(0.0)
    )
    delivered["net_gmv"] = delivered["gmv"] + delivered["refund_gmv"]
    delivered["ist_hour"] = delivered["created_at_ist"].dt.hour
    delivered["segment"] = delivered["ist_hour"].map(
        lambda hour: "Night" if hour < 4 else "Day"
    )
    return delivered


def question_answers(data: Any) -> dict[str, Any]:
    started = time.perf_counter()
    delivered = _delivered_with_refunds(data)
    since_launch = delivered[delivered["created_at_ist"] >= LAUNCH_TS].copy()

    q1 = int(len(delivered))
    q2 = (
        since_launch.groupby("city", as_index=False)
        .agg(
            gross_gmv=("gmv", "sum"),
            refund_gmv=("refund_gmv", "sum"),
            net_gmv=("net_gmv", "sum"),
        )
        .sort_values("net_gmv", ascending=False)
        .reset_index(drop=True)
    )
    q2["rank"] = q2.index + 1

    night_count = int((since_launch["segment"] == "Night").sum())
    day_count = int((since_launch["segment"] == "Day").sum())
    q3 = {
        "night_orders": night_count,
        "day_orders": day_count,
        "night_share_pct": night_count / len(since_launch) * 100,
    }

    q4 = since_launch.groupby("segment")["gmv"].mean().to_dict()
    since_launch["is_on_time"] = (
        since_launch["delivered_minutes"]
        <= since_launch["promised_minutes"]
    )
    q5 = (
        since_launch.groupby("segment")["is_on_time"].mean().mul(100).to_dict()
    )

    order_fact = data.order_fact[
        [
            "hour_band",
            "order_id",
            "customer_id",
            "store_id",
            "experiment_group",
            "gmv",
            "refund_gmv",
            "variable_contribution_scen_a",
            "variable_contribution_scen_b",
            "variable_contribution_scen_c",
        ]
    ].copy()
    night_fixed_cost = float(
        data.cost_fact[
            data.cost_fact["hour_band"] == "Night"
        ]["fixed_cost_inr"].sum()
    )
    q6 = {}
    for segment, frame in order_fact.groupby("hour_band"):
        fixed = night_fixed_cost if segment == "Night" else 0.0
        q6[segment] = {
            "orders": int(len(frame)),
            "variable_contribution_scen_a": float(
                frame["variable_contribution_scen_a"].sum()
            ),
            "variable_contribution_scen_a_per_order": float(
                frame["variable_contribution_scen_a"].mean()
            ),
            "operating_contribution_scen_a": float(
                frame["variable_contribution_scen_a"].sum() - fixed
            ),
            "operating_contribution_scen_a_per_order": float(
                (frame["variable_contribution_scen_a"].sum() - fixed)
                / len(frame)
            ),
            "operating_contribution_scen_b_per_order": float(
                (frame["variable_contribution_scen_b"].sum() - fixed)
                / len(frame)
            ),
            "operating_contribution_scen_c_per_order": float(
                (frame["variable_contribution_scen_c"].sum() - fixed)
                / len(frame)
            ),
        }

    night = order_fact[order_fact["hour_band"] == "Night"].copy()
    store_city = data.store_dim.set_index("store_id")["city"].to_dict()
    night["city"] = night["store_id"].map(store_city)
    city_fixed = (
        data.cost_fact[
            data.cost_fact["hour_band"] == "Night"
        ]
        .merge(
            data.store_dim[["store_id", "city"]],
            on="store_id",
            how="left",
            validate="many_to_one",
        )
        .groupby("city")["fixed_cost_inr"]
        .sum()
    )
    city_contribution = (
        night.groupby("city", as_index=False)
        .agg(
            orders=("order_id", "count"),
            variable_contribution=("variable_contribution_scen_a", "sum"),
        )
    )
    city_contribution["fixed_cost"] = city_contribution["city"].map(city_fixed)
    city_contribution["operating_per_order"] = (
        city_contribution["variable_contribution"]
        - city_contribution["fixed_cost"]
    ) / city_contribution["orders"]
    q7 = city_contribution.sort_values(
        "operating_per_order"
    ).reset_index(drop=True)

    night_customer_counts = night.groupby("customer_id")["order_id"].count()
    q8 = float((night_customer_counts >= 2).mean() * 100)

    q9 = (
        order_fact.groupby("hour_band")
        .apply(
            lambda frame: frame["refund_gmv"].abs().sum()
            / frame["gmv"].sum()
            * 100,
            include_groups=False,
        )
        .to_dict()
    )

    raw_duplicate_extra = int(
        data.raw_orders.duplicated(
            subset=["order_id", "status"], keep="first"
        ).sum()
    )
    test_mask = data.raw_orders["is_test"].astype(bool)
    test_duplicate_extra = int(
        data.raw_orders.loc[test_mask]
        .duplicated(subset=["order_id", "status"], keep="first")
        .sum()
    )
    q10 = {
        "non_test_duplicate_rows_removed": int(len(data.duplicate_log)),
        "test_duplicate_rows_in_total": test_duplicate_extra,
        "total_raw_duplicate_extra_rows": raw_duplicate_extra,
    }

    q11 = int(
        (data.raw_orders["source_system"] == "legacy_pos").sum()
    )

    order_counts = night.groupby("experiment_group")["order_id"].count()
    users = data.assignments.groupby("experiment_group")[
        "customer_id"
    ].nunique()
    per_user = order_counts / users
    q12 = {
        "treatment_orders": int(order_counts["free_delivery"]),
        "control_orders": int(order_counts["control"]),
        "treatment_users": int(users["free_delivery"]),
        "control_users": int(users["control"]),
        "treatment_orders_per_user": float(per_user["free_delivery"]),
        "control_orders_per_user": float(per_user["control"]),
        "lift_pct": float(
            per_user["free_delivery"] / per_user["control"] * 100 - 100
        ),
    }

    answers = {
        "q1": q1,
        "q2": q2,
        "q3": q3,
        "q4": q4,
        "q5": q5,
        "q6": q6,
        "q7": q7,
        "q8": q8,
        "q9": q9,
        "q10": q10,
        "q11": q11,
        "q12": q12,
    }
    logger.info(
        "performance.calculation name=question_answers seconds=%.3f",
        time.perf_counter() - started,
    )
    return answers


@st.cache_data(show_spinner=False)
def _cached_question_answers(
    _data: Any,
    source_signature: tuple[tuple[str, int, int], ...],
) -> dict[str, Any]:
    logger.debug("Calculating business questions for %d sources", len(source_signature))
    return question_answers(_data)


def cached_question_answers(data: Any) -> dict[str, Any]:
    started = time.perf_counter()
    answers = _cached_question_answers(
        data,
        project_data_signature(include_audit=True),
    )
    logger.info(
        "performance.calculation_cache name=question_answers seconds=%.3f",
        time.perf_counter() - started,
    )
    return answers


def dashboard_kpis(
    filtered_orders: pd.DataFrame,
    fixed_cost: float | None,
) -> dict[str, float | int | None]:
    orders = int(len(filtered_orders))
    gross_gmv = float(filtered_orders["gmv"].sum())
    refund_gmv = float(filtered_orders["refund_gmv"].sum())
    net_gmv = float(filtered_orders["net_gmv"].sum())
    variable_contribution = float(
        filtered_orders["variable_contribution_scen_a"].sum()
    )
    operating_contribution = (
        variable_contribution - fixed_cost
        if fixed_cost is not None
        else None
    )
    repeat_rate = None
    if "customer_id" in filtered_orders:
        customer_counts = filtered_orders.groupby("customer_id")[
            "order_id"
        ].count()
        repeat_rate = float((customer_counts >= 2).mean() * 100)

    night_share = (
        float(
            filtered_orders[
                filtered_orders["hour_band"] == "Night"
            ].shape[0]
            / orders
            * 100
        )
        if orders
        else 0.0
    )

    return {
        "orders": orders,
        "gross_gmv": gross_gmv,
        "refund_gmv": refund_gmv,
        "net_gmv": net_gmv,
        "aov": gross_gmv / orders if orders else 0.0,
        "variable_contribution": variable_contribution,
        "variable_contribution_per_order": (
            variable_contribution / orders if orders else 0.0
        ),
        "operating_contribution": operating_contribution,
        "operating_contribution_per_order": (
            operating_contribution / orders
            if operating_contribution is not None and orders
            else None
        ),
        "repeat_rate": repeat_rate,
        "night_share": night_share,
        "on_time_pct": (
            float(filtered_orders["is_on_time"].mean() * 100)
            if orders
            else 0.0
        ),
        "refund_rate": (
            float(abs(refund_gmv) / gross_gmv * 100)
            if gross_gmv
            else 0.0
        ),
    }


def customer_metrics(filtered_orders: pd.DataFrame) -> dict[str, Any]:
    customer_counts = filtered_orders.groupby("customer_id")[
        "order_id"
    ].count()
    unique_customers = int(customer_counts.shape[0])
    repeat_customers = int((customer_counts >= 2).sum())
    one_time_customers = int((customer_counts == 1).sum())
    repeat_rate = (
        repeat_customers / unique_customers * 100
        if unique_customers
        else 0.0
    )

    night = filtered_orders[
        filtered_orders["hour_band"] == "Night"
    ]
    day = filtered_orders[
        filtered_orders["hour_band"] == "Day"
    ]
    night_counts = night.groupby("customer_id")["order_id"].count()
    day_counts = day.groupby("customer_id")["order_id"].count()

    city = (
        filtered_orders.groupby("city", as_index=False)
        .agg(
            orders=("order_id", "count"),
            customers=("customer_id", "nunique"),
            repeat_customers=("customer_id", lambda ids: int(
                (filtered_orders.loc[
                    filtered_orders["customer_id"].isin(ids),
                    "customer_id"
                ].value_counts() >= 2).sum()
            )),
        )
    )
    city["orders_per_customer"] = city["orders"] / city["customers"]

    frequency = customer_counts.value_counts().sort_index()
    frequency_table = pd.DataFrame(
        {
            "orders_per_customer": frequency.index.astype(int),
            "customers": frequency.values.astype(int),
        }
    )

    return {
        "unique_customers": unique_customers,
        "repeat_customers": repeat_customers,
        "one_time_customers": one_time_customers,
        "repeat_rate": repeat_rate,
        "average_orders_per_customer": float(customer_counts.mean()),
        "median_orders_per_customer": float(customer_counts.median()),
        "night_unique_customers": int(night_counts.shape[0]),
        "night_repeat_rate": float(
            (night_counts >= 2).mean() * 100
        ) if not night_counts.empty else 0.0,
        "day_unique_customers": int(day_counts.shape[0]),
        "day_repeat_rate": float(
            (day_counts >= 2).mean() * 100
        ) if not day_counts.empty else 0.0,
        "frequency_table": frequency_table,
        "city_table": city,
    }


def data_quality_metrics(data: Any) -> dict[str, Any]:
    started = time.perf_counter()
    raw = data.raw_orders
    exact_duplicate_extra = int(raw.duplicated(keep="first").sum())
    raw_duplicate_extra = int(
        raw.duplicated(subset=["order_id", "status"], keep="first").sum()
    )
    test_mask = raw["is_test"].astype(bool)
    test_duplicate_extra = int(
        raw.loc[test_mask]
        .duplicated(subset=["order_id", "status"], keep="first")
        .sum()
    )
    unique_test_orders = int(raw.loc[test_mask, "order_id"].nunique())
    canonical_duplicate_extra = raw_duplicate_extra - exact_duplicate_extra

    funnel = pd.DataFrame(
        [
            ["Raw rows", len(raw)],
            ["Test rows excluded", int(test_mask.sum())],
            ["Non-test duplicate rows removed", len(data.duplicate_log)],
            ["Cleaned order rows", len(data.cleaned_orders)],
            ["Cleaned delivered orders", int(
                (data.cleaned_orders["status"] == "DELIVERED").sum()
            )],
            ["Refund records reconciled", len(data.refunds)],
        ],
        columns=["Stage", "Count"],
    )

    validation = {
        "Raw row count": "PASS" if len(raw) == 340249 else "FAIL",
        "Duplicate reconciliation": "PASS" if (
            len(data.duplicate_log) + test_duplicate_extra
            == raw_duplicate_extra
        ) else "FAIL",
        "Test-row/order reconciliation": "PASS" if (
            int(test_mask.sum()) - unique_test_orders
            == test_duplicate_extra
        ) else "FAIL",
        "Refund linkage": "PASS" if len(data.refunds) == 10005 else "FAIL",
        "Delivered order count": "PASS" if (
            (data.cleaned_orders["status"] == "DELIVERED").sum()
            == 316981
        ) else "FAIL",
        "UTC timestamp count": "PASS" if (
            raw["created_at"].str.endswith("Z").sum() == 102224
        ) else "FAIL",
        "City standardisation": "PASS" if (
            data.cleaned_orders["city"].nunique() == 4
        ) else "FAIL",
    }

    metrics = {
        "raw_rows": len(raw),
        "cleaned_delivered_orders": int(
            (data.cleaned_orders["status"] == "DELIVERED").sum()
        ),
        "cleaned_order_rows": len(data.cleaned_orders),
        "test_rows_excluded": int(test_mask.sum()),
        "unique_test_orders": unique_test_orders,
        "raw_duplicate_extra_rows": raw_duplicate_extra,
        "exact_duplicate_rows": exact_duplicate_extra,
        "canonical_duplicate_rows": canonical_duplicate_extra,
        "test_duplicate_extra_rows": test_duplicate_extra,
        "non_test_duplicate_rows": len(data.duplicate_log),
        "utc_rows": int(raw["created_at"].str.endswith("Z").sum()),
        "refund_records": len(data.refunds),
        "cancelled_rows": int(
            (data.cleaned_orders["status"] == "CANCELLED").sum()
        ),
        "raw_city_variants": int(raw["city"].nunique()),
        "canonical_cities": int(data.cleaned_orders["city"].nunique()),
        "funnel": funnel,
        "validation": validation,
    }
    logger.info(
        "performance.calculation name=data_quality_metrics seconds=%.3f",
        time.perf_counter() - started,
    )
    return metrics


@st.cache_data(show_spinner=False)
def _cached_data_quality_metrics(
    _data: Any,
    source_signature: tuple[tuple[str, int, int], ...],
) -> dict[str, Any]:
    logger.debug(
        "Calculating data quality for %d sources", len(source_signature)
    )
    return data_quality_metrics(_data)


def cached_data_quality_metrics(data: Any) -> dict[str, Any]:
    started = time.perf_counter()
    metrics = _cached_data_quality_metrics(
        data,
        project_data_signature(include_audit=True),
    )
    logger.info(
        "performance.calculation_cache name=data_quality_metrics seconds=%.3f",
        time.perf_counter() - started,
    )
    return metrics


def experiment_analysis(data: Any) -> ExperimentResult:
    started = time.perf_counter()
    night_columns = [
        "hour_band",
        "order_id",
        "customer_id",
        "experiment_group",
        "variable_contribution_scen_a",
        "delivery_fee",
        "gmv",
        "discount",
        "rider_cost",
        "packaging_cost",
        "week_start",
        "week_label",
    ]
    night = data.order_fact.loc[
        data.order_fact["hour_band"] == "Night",
        night_columns,
    ].copy()
    counts = night.groupby("experiment_group")["order_id"].count()
    users = data.assignments.groupby("experiment_group")[
        "customer_id"
    ].nunique()

    user_counts = {}
    converted = {}
    for group in ("control", "free_delivery"):
        group_counts = night[night["experiment_group"] == group].groupby(
            "customer_id"
        )["order_id"].count()
        group_users = data.assignments[
            data.assignments["experiment_group"] == group
        ]["customer_id"]
        user_counts[group] = group_users.map(group_counts).fillna(0)
        converted[group] = int((group_counts > 0).sum())

    control = user_counts["control"]
    treatment = user_counts["free_delivery"]
    difference = float(treatment.mean() - control.mean())
    variance_t = float(treatment.var(ddof=1))
    variance_c = float(control.var(ddof=1))
    se = float(np.sqrt(variance_t / len(treatment) + variance_c / len(control)))
    df = float(
        (variance_t / len(treatment) + variance_c / len(control)) ** 2
        / (
            (variance_t / len(treatment)) ** 2 / (len(treatment) - 1)
            + (variance_c / len(control)) ** 2 / (len(control) - 1)
        )
    )
    critical = float(student_t.ppf(0.975, df))
    p_value = float(ttest_ind(treatment, control, equal_var=False).pvalue)

    treatment_contribution = float(
        night[night["experiment_group"] == "free_delivery"][
            "variable_contribution_scen_a"
        ].sum()
        / users["free_delivery"]
    )
    control_contribution = float(
        night[night["experiment_group"] == "control"][
            "variable_contribution_scen_a"
        ].sum()
        / users["control"]
    )
    treatment_contribution_per_order = float(
        night[night["experiment_group"] == "free_delivery"][
            "variable_contribution_scen_a"
        ].sum()
        / counts["free_delivery"]
    )
    required_orders_per_user = (
        control_contribution / treatment_contribution_per_order
    )
    break_even_lift_pct = (
        required_orders_per_user
        / (counts["free_delivery"] / users["free_delivery"])
        - 1
    ) * 100

    all_orders = data.order_fact[
        [
            "experiment_group",
            "variable_contribution_scen_a",
            "gmv",
            "discount",
            "rider_cost",
            "packaging_cost",
        ]
    ].copy()
    combined = all_orders.groupby("experiment_group")[
        "variable_contribution_scen_a"
    ].sum() / users

    control_fee = float(
        night[night["experiment_group"] == "control"]["delivery_fee"].mean()
    )
    subsidy = float(counts["free_delivery"] * control_fee)

    margin_rate = float(data.cost_sheet["gross_margin_on_goods"])
    all_orders["_goods_margin"] = margin_rate * (
        all_orders["gmv"] - all_orders["discount"]
    )
    all_orders["_fulfillment_cost"] = (
        all_orders["rider_cost"] + all_orders["packaging_cost"]
    )
    margin_per_user = (
        all_orders.groupby("experiment_group")["_goods_margin"].sum()
        / users
    )
    fulfillment_per_user = (
        all_orders.groupby("experiment_group")["_fulfillment_cost"].sum()
        / users
    )

    treatment_aov = float(
        night[night["experiment_group"] == "free_delivery"]["gmv"].mean()
    )
    control_aov = float(
        night[night["experiment_group"] == "control"]["gmv"].mean()
    )
    treatment_gmv_per_user = float(
        night[night["experiment_group"] == "free_delivery"]["gmv"].sum()
        / users["free_delivery"]
    )
    control_gmv_per_user = float(
        night[night["experiment_group"] == "control"]["gmv"].sum()
        / users["control"]
    )

    srm_p_value = float(
        chisquare(
            [users["control"], users["free_delivery"]],
            f_exp=[users.sum() / 2, users.sum() / 2],
        ).pvalue
    )

    assignments_with_city = data.assignments.merge(
        data.customers[["customer_id", "city"]],
        on="customer_id",
        how="left",
        validate="many_to_one",
    )
    city_table = pd.crosstab(
        assignments_with_city["city"],
        assignments_with_city["experiment_group"],
    )
    city_balance_p_value = float(
        chi2_contingency(city_table).pvalue
    )

    prelaunch_mask = (
        (data.cleaned_orders["status"] == "DELIVERED")
        & (data.cleaned_orders["created_at_ist"] < LAUNCH_TS)
    )
    prelaunch = data.cleaned_orders.loc[
        prelaunch_mask, ["customer_id"]
    ].merge(
        data.assignments[["customer_id", "experiment_group"]],
        on="customer_id",
        how="inner",
        validate="many_to_one",
    )
    prelaunch_counts = prelaunch.groupby(
        ["experiment_group", "customer_id"]
    ).size()
    prelaunch_user_counts = {}
    for group in ("control", "free_delivery"):
        group_users = data.assignments[
            data.assignments["experiment_group"] == group
        ]["customer_id"]
        prelaunch_user_counts[group] = group_users.map(
            prelaunch_counts[group]
        ).fillna(0)
    prelaunch_p_value = float(
        ttest_ind(
            prelaunch_user_counts["free_delivery"],
            prelaunch_user_counts["control"],
            equal_var=False,
        ).pvalue
    )

    weekly = (
        night.groupby(
            ["week_start", "week_label", "experiment_group"],
            as_index=False,
        )
        .agg(
            orders=("order_id", "count"),
            contribution=("variable_contribution_scen_a", "sum"),
        )
    )
    weekly["orders_per_user"] = weekly.apply(
        lambda row: row["orders"] / users[row["experiment_group"]],
        axis=1,
    )
    weekly["contribution_per_user"] = weekly.apply(
        lambda row: row["contribution"] / users[row["experiment_group"]],
        axis=1,
    )
    weekly = weekly.sort_values(["week_start", "experiment_group"])

    treatment_orders_per_user = counts["free_delivery"] / users["free_delivery"]
    control_orders_per_user = counts["control"] / users["control"]

    result = ExperimentResult(
        treatment_users=int(users["free_delivery"]),
        control_users=int(users["control"]),
        treatment_orders=int(counts["free_delivery"]),
        control_orders=int(counts["control"]),
        treatment_orders_per_user=float(treatment_orders_per_user),
        control_orders_per_user=float(control_orders_per_user),
        lift_pct=float(
            treatment_orders_per_user / control_orders_per_user * 100 - 100
        ),
        difference=difference,
        ci_low=difference - critical * se,
        ci_high=difference + critical * se,
        p_value=p_value,
        treatment_contribution_per_user=treatment_contribution,
        control_contribution_per_user=control_contribution,
        contribution_difference_per_user=treatment_contribution
        - control_contribution,
        combined_contribution_difference_per_user=float(
            combined["free_delivery"] - combined["control"]
        ),
        subsidy_inr=subsidy,
        incremental_goods_margin_per_user=float(
            margin_per_user["free_delivery"] - margin_per_user["control"]
        ),
        incremental_fulfillment_cost_per_user=float(
            fulfillment_per_user["free_delivery"]
            - fulfillment_per_user["control"]
        ),
        treatment_converted_users=converted["free_delivery"],
        control_converted_users=converted["control"],
        treatment_conversion_rate=converted["free_delivery"]
        / users["free_delivery"] * 100,
        control_conversion_rate=converted["control"]
        / users["control"] * 100,
        treatment_aov=treatment_aov,
        control_aov=control_aov,
        treatment_gmv_per_user=treatment_gmv_per_user,
        control_gmv_per_user=control_gmv_per_user,
        required_orders_per_user=required_orders_per_user,
        break_even_lift_pct=break_even_lift_pct,
        srm_p_value=srm_p_value,
        city_balance_p_value=city_balance_p_value,
        prelaunch_p_value=prelaunch_p_value,
        weekly_trends=weekly,
    )
    logger.info(
        "performance.calculation name=experiment_analysis seconds=%.3f",
        time.perf_counter() - started,
    )
    return result


@st.cache_data(show_spinner=False)
def _cached_experiment_analysis(
    _data: Any,
    source_signature: tuple[tuple[str, int, int], ...],
) -> ExperimentResult:
    logger.debug(
        "Calculating experiment metrics for %d sources",
        len(source_signature),
    )
    return experiment_analysis(_data)


def cached_experiment_analysis(data: Any) -> ExperimentResult:
    started = time.perf_counter()
    result = _cached_experiment_analysis(
        data,
        project_data_signature(include_experiment=True),
    )
    logger.info(
        "performance.calculation_cache name=experiment_analysis seconds=%.3f",
        time.perf_counter() - started,
    )
    return result
