"""
Prepare dashboard-ready CSV exports for the Zippto Night Owl v1.1 Power BI project.

This script reads the processed datasets and reuses the analytical definitions in
scripts/analytics_engine.py without invoking the engine's main function.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from typing import Any

import pandas as pd

from analytics_engine import (
    LAUNCH_TS_IST,
    compute_store_night_calendar,
    enrich_delivered_orders,
    load_inputs,
)


ROOT_DIR = Path(__file__).resolve().parent.parent
POWERBI_DIR = ROOT_DIR / "powerbi_data"


def require_close(actual: float, expected: float, label: str, tolerance: float = 0.01) -> None:
    if abs(float(actual) - float(expected)) > tolerance:
        raise RuntimeError(
            f"Validation failed for {label}: actual={actual}, expected={expected}"
        )


def require_equal(actual: Any, expected: Any, label: str) -> None:
    if actual != expected:
        raise RuntimeError(
            f"Validation failed for {label}: actual={actual}, expected={expected}"
        )


def period_dates(deliv: pd.DataFrame) -> tuple[str, str]:
    start = LAUNCH_TS_IST.isoformat()
    end = deliv["created_at_ist"].max().isoformat()
    return start, end


def summarize_slice(
    df: pd.DataFrame,
    segment: str,
    fixed_cost: float,
) -> dict[str, Any]:
    delivered_orders = int(len(df))
    gross_gmv = float(df["gmv"].sum())
    refund_gmv = float(df["refund_gmv"].sum())
    variable_a = float(df["var_cm_scen_a_gross"].sum())
    variable_b = float(df["var_cm_scen_b_margin_adj"].sum())
    variable_c = float(df["var_cm_scen_c_full_refund"].sum())

    return {
        "segment": segment,
        "delivered_orders": delivered_orders,
        "refunded_orders": int(df["is_refunded"].sum()),
        "gross_gmv_inr": round(gross_gmv, 2),
        "refund_gmv_inr": round(refund_gmv, 2),
        "net_gmv_inr": round(float(df["net_gmv"].sum()), 2),
        "discount_inr": round(float(df["discount"].sum()), 2),
        "net_revenue_gross_inr": round(float(df["net_revenue_gross"].sum()), 2),
        "variable_cost_inr": round(float(df["variable_cost"].sum()), 2),
        "night_store_fixed_cost_inr": round(float(fixed_cost), 2),
        "variable_contribution_scen_a_inr": round(variable_a, 2),
        "variable_contribution_scen_b_inr": round(variable_b, 2),
        "variable_contribution_scen_c_inr": round(variable_c, 2),
        "operating_net_contribution_scen_a_inr": round(variable_a - fixed_cost, 2),
        "operating_net_contribution_scen_b_inr": round(variable_b - fixed_cost, 2),
        "operating_net_contribution_scen_c_inr": round(variable_c - fixed_cost, 2),
        "aov_gross_inr": round(gross_gmv / delivered_orders, 2) if delivered_orders else None,
        "refund_rate_pct": (
            round(abs(refund_gmv) / gross_gmv * 100, 2) if gross_gmv else None
        ),
    }


def build_executive_kpis(
    since_launch: pd.DataFrame,
    total_night_fixed_cost: float,
) -> pd.DataFrame:
    start, end = period_dates(since_launch)
    rows = []

    for segment in ("Night", "Day"):
        segment_df = since_launch[since_launch["segment"] == segment]
        fixed_cost = total_night_fixed_cost if segment == "Night" else 0.0
        row = summarize_slice(segment_df, segment, fixed_cost)
        row["period_start_ist"] = start
        row["period_end_ist"] = end
        rows.append(row)

    columns = [
        "segment",
        "period_start_ist",
        "period_end_ist",
        "delivered_orders",
        "refunded_orders",
        "gross_gmv_inr",
        "refund_gmv_inr",
        "net_gmv_inr",
        "discount_inr",
        "net_revenue_gross_inr",
        "variable_cost_inr",
        "night_store_fixed_cost_inr",
        "variable_contribution_scen_a_inr",
        "variable_contribution_scen_b_inr",
        "variable_contribution_scen_c_inr",
        "operating_net_contribution_scen_a_inr",
        "operating_net_contribution_scen_b_inr",
        "operating_net_contribution_scen_c_inr",
        "aov_gross_inr",
        "refund_rate_pct",
    ]
    return pd.DataFrame(rows)[columns]


def build_city_profitability(
    since_launch: pd.DataFrame,
    stores: pd.DataFrame,
    n_nights: int,
    night_cost_per_store_night: float,
) -> pd.DataFrame:
    start, end = period_dates(since_launch)
    city_night_stores = (
        stores[stores["night_enabled"]]
        .groupby("city")["store_id"]
        .nunique()
        .to_dict()
    )
    rows = []

    for city in sorted(stores["city"].unique()):
        city_df = since_launch[since_launch["city"] == city]
        city_fixed_cost = (
            city_night_stores.get(city, 0)
            * n_nights
            * night_cost_per_store_night
        )
        for segment in ("Night", "Day"):
            segment_df = city_df[city_df["segment"] == segment]
            fixed_cost = city_fixed_cost if segment == "Night" else 0.0
            row = summarize_slice(segment_df, segment, fixed_cost)
            row["city"] = city
            row["night_enabled_store_count"] = int(city_night_stores.get(city, 0))
            row["period_start_ist"] = start
            row["period_end_ist"] = end
            rows.append(row)

    columns = [
        "city",
        "segment",
        "period_start_ist",
        "period_end_ist",
        "night_enabled_store_count",
        "delivered_orders",
        "refunded_orders",
        "gross_gmv_inr",
        "refund_gmv_inr",
        "net_gmv_inr",
        "discount_inr",
        "net_revenue_gross_inr",
        "variable_cost_inr",
        "night_store_fixed_cost_inr",
        "variable_contribution_scen_a_inr",
        "variable_contribution_scen_b_inr",
        "variable_contribution_scen_c_inr",
        "operating_net_contribution_scen_a_inr",
        "operating_net_contribution_scen_b_inr",
        "operating_net_contribution_scen_c_inr",
        "aov_gross_inr",
        "refund_rate_pct",
    ]
    return pd.DataFrame(rows)[columns]


def build_store_performance(
    since_launch: pd.DataFrame,
    stores: pd.DataFrame,
    n_nights: int,
    night_cost_per_store_night: float,
) -> pd.DataFrame:
    rows = []
    night_stores = stores[stores["night_enabled"]].sort_values(["city", "store_id"])

    for _, store_row in night_stores.iterrows():
        store_id = store_row["store_id"]
        store_df = since_launch[
            (since_launch["store_id"] == store_id)
            & (since_launch["segment"] == "Night")
        ]
        fixed_cost = n_nights * night_cost_per_store_night
        summary = summarize_slice(store_df, "Night", fixed_cost)
        delivered_orders = summary["delivered_orders"]
        orders_per_store_night = delivered_orders / n_nights
        variable_a_per_order = (
            summary["variable_contribution_scen_a_inr"] / delivered_orders
            if delivered_orders
            else None
        )

        if variable_a_per_order and variable_a_per_order > 0:
            break_even_orders = night_cost_per_store_night / variable_a_per_order
            break_even_gap = orders_per_store_night - break_even_orders
            break_even_status = (
                "At/above break-even" if break_even_gap >= 0 else "Below break-even"
            )
        else:
            break_even_orders = None
            break_even_gap = None
            break_even_status = "No positive Scenario A variable contribution"

        summary.update(
            {
                "store_id": store_id,
                "city": store_row["city"],
                "night_calendar_days": int(n_nights),
                "orders_per_store_night": round(orders_per_store_night, 4),
                "fixed_cost_per_order_inr": (
                    round(fixed_cost / delivered_orders, 2)
                    if delivered_orders
                    else None
                ),
                "variable_contribution_scen_a_per_order_inr": (
                    round(variable_a_per_order, 2)
                    if variable_a_per_order is not None
                    else None
                ),
                "operating_net_contribution_scen_a_per_order_inr": (
                    round(
                        summary["operating_net_contribution_scen_a_inr"]
                        / delivered_orders,
                        2,
                    )
                    if delivered_orders
                    else None
                ),
                "variable_contribution_scen_b_per_order_inr": (
                    round(
                        summary["variable_contribution_scen_b_inr"] / delivered_orders,
                        2,
                    )
                    if delivered_orders
                    else None
                ),
                "operating_net_contribution_scen_b_per_order_inr": (
                    round(
                        summary["operating_net_contribution_scen_b_inr"]
                        / delivered_orders,
                        2,
                    )
                    if delivered_orders
                    else None
                ),
                "variable_contribution_scen_c_per_order_inr": (
                    round(
                        summary["variable_contribution_scen_c_inr"] / delivered_orders,
                        2,
                    )
                    if delivered_orders
                    else None
                ),
                "operating_net_contribution_scen_c_per_order_inr": (
                    round(
                        summary["operating_net_contribution_scen_c_inr"]
                        / delivered_orders,
                        2,
                    )
                    if delivered_orders
                    else None
                ),
                "approx_break_even_orders_per_store_night_scen_a": (
                    round(break_even_orders, 2)
                    if break_even_orders is not None
                    else None
                ),
                "gap_to_break_even_orders_per_store_night_scen_a": (
                    round(break_even_gap, 2)
                    if break_even_gap is not None
                    else None
                ),
                "break_even_status_scen_a": break_even_status,
            }
        )
        rows.append(summary)

    columns = [
        "store_id",
        "city",
        "segment",
        "night_calendar_days",
        "delivered_orders",
        "orders_per_store_night",
        "refunded_orders",
        "gross_gmv_inr",
        "refund_gmv_inr",
        "net_gmv_inr",
        "net_revenue_gross_inr",
        "variable_cost_inr",
        "night_store_fixed_cost_inr",
        "fixed_cost_per_order_inr",
        "variable_contribution_scen_a_inr",
        "variable_contribution_scen_a_per_order_inr",
        "operating_net_contribution_scen_a_inr",
        "operating_net_contribution_scen_a_per_order_inr",
        "variable_contribution_scen_b_inr",
        "variable_contribution_scen_b_per_order_inr",
        "operating_net_contribution_scen_b_inr",
        "operating_net_contribution_scen_b_per_order_inr",
        "variable_contribution_scen_c_inr",
        "variable_contribution_scen_c_per_order_inr",
        "operating_net_contribution_scen_c_inr",
        "operating_net_contribution_scen_c_per_order_inr",
        "approx_break_even_orders_per_store_night_scen_a",
        "gap_to_break_even_orders_per_store_night_scen_a",
        "break_even_status_scen_a",
    ]
    return pd.DataFrame(rows)[columns]


def build_daily_trends(
    since_launch: pd.DataFrame,
    total_night_stores: int,
    night_cost_per_store_night: float,
) -> pd.DataFrame:
    rows = []
    night_fixed_cost_per_day = total_night_stores * night_cost_per_store_night

    for date in sorted(since_launch["ist_date"].unique()):
        date_df = since_launch[since_launch["ist_date"] == date]
        for segment in ("Night", "Day"):
            segment_df = date_df[date_df["segment"] == segment]
            fixed_cost = (
                night_fixed_cost_per_day if segment == "Night" else 0.0
            )
            row = summarize_slice(segment_df, segment, fixed_cost)
            row["date_ist"] = date.isoformat()
            rows.append(row)

    columns = [
        "date_ist",
        "segment",
        "delivered_orders",
        "refunded_orders",
        "gross_gmv_inr",
        "refund_gmv_inr",
        "net_gmv_inr",
        "discount_inr",
        "net_revenue_gross_inr",
        "variable_cost_inr",
        "night_store_fixed_cost_inr",
        "variable_contribution_scen_a_inr",
        "variable_contribution_scen_b_inr",
        "variable_contribution_scen_c_inr",
        "operating_net_contribution_scen_a_inr",
        "operating_net_contribution_scen_b_inr",
        "operating_net_contribution_scen_c_inr",
        "aov_gross_inr",
        "refund_rate_pct",
    ]
    return pd.DataFrame(rows)[columns]


def build_experiment_output(
    since_launch: pd.DataFrame,
    assignments: pd.DataFrame,
) -> pd.DataFrame:
    night = since_launch[since_launch["segment"] == "Night"].merge(
        assignments[["customer_id", "experiment_group"]],
        on="customer_id",
        how="left",
        validate="many_to_one",
    )
    if night["experiment_group"].isna().any():
        raise RuntimeError("Experiment night orders have missing experiment groups.")

    assigned_users = (
        assignments.groupby("experiment_group")["customer_id"].nunique().to_dict()
    )
    rows = []
    group_summaries = {}

    for group in ("control", "free_delivery"):
        group_df = night[night["experiment_group"] == group]
        users = int(assigned_users[group])
        orders = int(len(group_df))
        scenario_a_total = float(group_df["var_cm_scen_a_gross"].sum())
        scenario_b_total = float(group_df["var_cm_scen_b_margin_adj"].sum())
        scenario_c_total = float(group_df["var_cm_scen_c_full_refund"].sum())

        group_summaries[group] = {
            "assigned_users": users,
            "delivered_night_orders": orders,
            "orders_per_assigned_user": orders / users,
            "scenario_a_contribution_per_assigned_user_inr": scenario_a_total / users,
            "scenario_a_contribution_per_order_inr": scenario_a_total / orders,
            "scenario_b_contribution_per_assigned_user_inr": scenario_b_total / users,
            "scenario_c_contribution_per_assigned_user_inr": scenario_c_total / users,
        }

    control = group_summaries["control"]
    treatment = group_summaries["free_delivery"]
    treatment_lift = (
        treatment["orders_per_assigned_user"]
        / control["orders_per_assigned_user"]
        - 1
    ) * 100
    contribution_difference = (
        treatment["scenario_a_contribution_per_assigned_user_inr"]
        - control["scenario_a_contribution_per_assigned_user_inr"]
    )

    for group in ("control", "free_delivery"):
        summary = group_summaries[group]
        row = {
            "experiment_group": group,
            "assigned_users": summary["assigned_users"],
            "delivered_night_orders": summary["delivered_night_orders"],
            "orders_per_assigned_user": round(
                summary["orders_per_assigned_user"], 5
            ),
            "scenario_a_contribution_per_assigned_user_inr": round(
                summary["scenario_a_contribution_per_assigned_user_inr"], 4
            ),
            "scenario_b_contribution_per_assigned_user_inr": round(
                summary["scenario_b_contribution_per_assigned_user_inr"], 4
            ),
            "scenario_c_contribution_per_assigned_user_inr": round(
                summary["scenario_c_contribution_per_assigned_user_inr"], 4
            ),
            "scenario_a_contribution_per_order_inr": round(
                summary["scenario_a_contribution_per_order_inr"], 4
            ),
            "night_order_lift_pct_vs_control": (
                round(treatment_lift, 2)
                if group == "free_delivery"
                else None
            ),
            "scenario_a_contribution_difference_per_assigned_user_inr": (
                round(contribution_difference, 4)
                if group == "free_delivery"
                else None
            ),
            "scenario_a_arm_level_impact_inr": (
                round(contribution_difference * treatment["assigned_users"], 2)
                if group == "free_delivery"
                else None
            ),
        }
        rows.append(row)

    columns = [
        "experiment_group",
        "assigned_users",
        "delivered_night_orders",
        "orders_per_assigned_user",
        "scenario_a_contribution_per_assigned_user_inr",
        "scenario_b_contribution_per_assigned_user_inr",
        "scenario_c_contribution_per_assigned_user_inr",
        "scenario_a_contribution_per_order_inr",
        "night_order_lift_pct_vs_control",
        "scenario_a_contribution_difference_per_assigned_user_inr",
        "scenario_a_arm_level_impact_inr",
    ]
    return pd.DataFrame(rows)[columns]


def week_start_for_date(date_value: Any) -> pd.Timestamp:
    launch_date = LAUNCH_TS_IST.normalize().tz_localize(None)
    date = pd.Timestamp(date_value).normalize()
    if date.tz is not None:
        date = date.tz_localize(None)
    days_from_launch = (date - launch_date).days
    week_index = max(days_from_launch // 7, 0)
    return launch_date + timedelta(days=week_index * 7)


def week_label_for_start(week_start: pd.Timestamp) -> str:
    week_end = week_start + timedelta(days=6)
    launch_date = LAUNCH_TS_IST.normalize().tz_localize(None)
    return (
        f"W{((week_start - launch_date).days // 7) + 1:02d} "
        f"{week_start.strftime('%d %b')}–{week_end.strftime('%d %b')}"
    )


def build_order_fact(
    since_launch: pd.DataFrame,
    assignments: pd.DataFrame,
) -> pd.DataFrame:
    order_fact = since_launch.merge(
        assignments[["customer_id", "experiment_group"]],
        on="customer_id",
        how="left",
        validate="many_to_one",
    )
    missing_groups = order_fact["experiment_group"].isna().sum()
    if missing_groups:
        raise RuntimeError(
            f"Missing experiment assignments for {int(missing_groups)} delivered orders."
        )

    order_fact["order_date"] = pd.to_datetime(order_fact["ist_date"])
    order_fact["week_start"] = order_fact["order_date"].map(week_start_for_date)
    order_fact["week_label"] = order_fact["week_start"].map(week_label_for_start)
    order_fact["hour_band"] = order_fact["segment"]
    order_fact["delivered_orders"] = 1
    order_fact["refunded_orders"] = order_fact["is_refunded"].astype(int)

    columns = [
        "order_id",
        "customer_id",
        "store_id",
        "city",
        "order_date",
        "week_start",
        "week_label",
        "hour_band",
        "ist_hour",
        "experiment_group",
        "gmv",
        "refund_gmv",
        "net_gmv",
        "discount",
        "delivery_fee",
        "rider_cost",
        "packaging_cost",
        "variable_cost",
        "var_cm_scen_a_gross",
        "var_cm_scen_b_margin_adj",
        "var_cm_scen_c_full_refund",
        "is_on_time",
        "delivered_orders",
        "refunded_orders",
    ]
    renamed = order_fact[columns].rename(
        columns={
            "ist_hour": "hour",
            "var_cm_scen_a_gross": "variable_contribution_scen_a",
            "var_cm_scen_b_margin_adj": "variable_contribution_scen_b",
            "var_cm_scen_c_full_refund": "variable_contribution_scen_c",
        }
    )
    return renamed


def build_experiment_user_fact(
    assignments: pd.DataFrame,
    customers: pd.DataFrame,
) -> pd.DataFrame:
    experiment_users = assignments.merge(
        customers[["customer_id", "city"]],
        on="customer_id",
        how="left",
        validate="one_to_one",
    )
    if experiment_users["city"].isna().any():
        raise RuntimeError("Experiment assignments contain missing customer cities.")
    return experiment_users[
        ["customer_id", "city", "experiment_group"]
    ].copy()


def build_dimension_tables(
    order_fact: pd.DataFrame,
    stores: pd.DataFrame,
    experiment_users: pd.DataFrame,
) -> dict[str, pd.DataFrame]:
    date_dim = (
        order_fact[["order_date", "week_start", "week_label"]]
        .drop_duplicates()
        .sort_values("order_date")
        .reset_index(drop=True)
    )
    date_dim["year"] = date_dim["order_date"].dt.year
    date_dim["month"] = date_dim["order_date"].dt.strftime("%B")
    date_dim["date_sort"] = date_dim["order_date"].astype("int64")

    week_dim = (
        date_dim[["week_start", "week_label"]]
        .drop_duplicates()
        .sort_values("week_start")
        .reset_index(drop=True)
    )
    week_dim["week_sort"] = range(1, len(week_dim) + 1)

    city_dim = (
        pd.DataFrame({"city": sorted(order_fact["city"].unique())})
        .assign(city_sort=lambda d: range(1, len(d) + 1))
    )
    hour_band_dim = pd.DataFrame(
        {
            "hour_band": ["Night", "Day"],
            "hour_band_sort": [1, 2],
        }
    )
    experiment_group_dim = pd.DataFrame(
        {
            "experiment_group": ["control", "free_delivery"],
            "experiment_group_sort": [1, 2],
        }
    )
    scenario_dim = pd.DataFrame(
        {
            "scenario": ["A", "B", "C"],
            "scenario_sort": [1, 2, 3],
        }
    )
    store_dim = stores[
        ["store_id", "city", "night_enabled"]
    ].sort_values(["city", "store_id"]).reset_index(drop=True)
    store_dim["store_sort"] = range(1, len(store_dim) + 1)

    return {
        "date_dim": date_dim,
        "week_dim": week_dim,
        "city_dim": city_dim,
        "hour_band_dim": hour_band_dim,
        "experiment_group_dim": experiment_group_dim,
        "scenario_dim": scenario_dim,
        "store_dim": store_dim,
    }


def build_night_store_night_cost_fact(
    stores: pd.DataFrame,
    n_nights: int,
    night_cost_per_store_night: float,
) -> pd.DataFrame:
    launch_date = LAUNCH_TS_IST.normalize()
    night_dates = pd.date_range(
        launch_date,
        launch_date + timedelta(days=n_nights - 1),
        freq="D",
    )
    night_stores = stores[stores["night_enabled"]]["store_id"].tolist()
    grid = pd.MultiIndex.from_product(
        [night_stores, night_dates, ["Night", "Day"]],
        names=["store_id", "night_date", "hour_band"],
    )
    cost_fact = grid.to_frame(index=False)
    cost_fact["week_start"] = cost_fact["night_date"].map(week_start_for_date)
    cost_fact["week_label"] = cost_fact["week_start"].map(week_label_for_start)
    cost_fact["fixed_cost_inr"] = (
        cost_fact["hour_band"].eq("Night").astype(float)
        * night_cost_per_store_night
    )
    cost_fact["store_night_key"] = (
        cost_fact["store_id"].astype(str)
        + "|"
        + cost_fact["night_date"].dt.strftime("%Y-%m-%d")
        + "|"
        + cost_fact["hour_band"]
    )
    return cost_fact[
        [
            "store_id",
            "night_date",
            "week_start",
            "week_label",
            "hour_band",
            "fixed_cost_inr",
            "store_night_key",
        ]
    ]


def validate_m5_outputs(
    order_fact: pd.DataFrame,
    experiment_users: pd.DataFrame,
    cost_fact: pd.DataFrame,
    dimensions: dict[str, pd.DataFrame],
) -> None:
    require_equal(len(order_fact), 173726, "Order fact row count")
    require_equal(
        int(order_fact["delivered_orders"].sum()),
        173726,
        "Order fact delivered orders",
    )
    require_equal(
        int(order_fact.loc[order_fact["hour_band"] == "Night", "delivered_orders"].sum()),
        29343,
        "Order fact Night orders",
    )
    require_equal(
        int(order_fact.loc[order_fact["hour_band"] == "Day", "delivered_orders"].sum()),
        144383,
        "Order fact Day orders",
    )
    require_close(
        order_fact.loc[order_fact["hour_band"] == "Night", "gmv"].mean(),
        475.08,
        "Order fact Night AOV",
        tolerance=0.01,
    )
    require_close(
        order_fact.loc[order_fact["hour_band"] == "Day", "gmv"].mean(),
        575.30,
        "Order fact Day AOV",
        tolerance=0.01,
    )
    require_close(
        order_fact.loc[order_fact["hour_band"] == "Night", "variable_contribution_scen_a"].sum(),
        1429286.57,
        "Order fact Night variable contribution",
    )
    require_close(
        cost_fact.loc[cost_fact["hour_band"] == "Night", "fixed_cost_inr"].sum(),
        2060800.00,
        "Night store-night fixed cost",
    )
    require_equal(len(cost_fact), 1792, "Night store-night cost fact rows")
    require_equal(len(experiment_users), 42000, "Experiment assignment fact rows")
    require_equal(
        int(experiment_users.groupby("experiment_group")["customer_id"].nunique()["control"]),
        20902,
        "Control assigned users",
    )
    require_equal(
        int(experiment_users.groupby("experiment_group")["customer_id"].nunique()["free_delivery"]),
        21098,
        "Treatment assigned users",
    )
    require_equal(len(dimensions["date_dim"]), 56, "Date dimension rows")
    require_equal(len(dimensions["week_dim"]), 8, "Week dimension rows")
    require_equal(len(dimensions["city_dim"]), 4, "City dimension rows")
    require_equal(len(dimensions["hour_band_dim"]), 2, "Hour-band dimension rows")
    require_equal(len(dimensions["experiment_group_dim"]), 2, "Experiment-group dimension rows")
    require_equal(len(dimensions["scenario_dim"]), 3, "Scenario dimension rows")


def validate_outputs(
    executive: pd.DataFrame,
    city: pd.DataFrame,
    store: pd.DataFrame,
    daily: pd.DataFrame,
    experiment: pd.DataFrame,
) -> None:
    executive_by_segment = executive.set_index("segment")
    night = executive_by_segment.loc["Night"]
    day = executive_by_segment.loc["Day"]

    require_equal(int(night["delivered_orders"]), 29343, "Night delivered orders")
    require_equal(int(day["delivered_orders"]), 144383, "Day delivered orders")
    require_close(
        night["variable_contribution_scen_a_inr"],
        1429286.57,
        "Night Scenario A Variable Contribution",
    )
    require_close(
        night["night_store_fixed_cost_inr"],
        2060800.00,
        "Night fixed cost",
    )
    require_close(
        night["operating_net_contribution_scen_a_inr"],
        -631513.43,
        "Night Scenario A Operating/Net Contribution",
    )
    require_close(
        night["operating_net_contribution_scen_b_inr"],
        -714893.05,
        "Night Scenario B Operating/Net Contribution",
    )
    require_close(
        night["operating_net_contribution_scen_c_inr"],
        -1010511.71,
        "Night Scenario C Operating/Net Contribution",
    )

    require_equal(
        int(city[city["segment"] == "Night"]["delivered_orders"].sum()),
        29343,
        "City Night orders",
    )
    require_equal(
        int(city[city["segment"] == "Day"]["delivered_orders"].sum()),
        144383,
        "City Day orders",
    )
    require_close(
        city[city["segment"] == "Night"][
            "operating_net_contribution_scen_a_inr"
        ].sum(),
        -631513.43,
        "City Night Scenario A Operating/Net Contribution",
        tolerance=0.02,
    )

    require_equal(len(store), 16, "Night-enabled store count")
    require_equal(
        int(store["delivered_orders"].sum()),
        29343,
        "Store Night orders",
    )
    require_close(
        store["night_store_fixed_cost_inr"].sum(),
        2060800.00,
        "Store fixed cost",
    )
    require_close(
        store["operating_net_contribution_scen_a_inr"].sum(),
        -631513.43,
        "Store Night Scenario A Operating/Net Contribution",
    )

    require_equal(len(daily), 112, "Daily trend row count")
    require_equal(
        int(daily[daily["segment"] == "Night"]["delivered_orders"].sum()),
        29343,
        "Daily Night orders",
    )
    require_equal(
        int(daily[daily["segment"] == "Day"]["delivered_orders"].sum()),
        144383,
        "Daily Day orders",
    )

    experiment_by_group = experiment.set_index("experiment_group")
    control = experiment_by_group.loc["control"]
    treatment = experiment_by_group.loc["free_delivery"]

    require_equal(int(control["assigned_users"]), 20902, "Control assigned users")
    require_equal(int(treatment["assigned_users"]), 21098, "Treatment assigned users")
    require_equal(
        int(control["delivered_night_orders"]),
        13589,
        "Control delivered night orders",
    )
    require_equal(
        int(treatment["delivered_night_orders"]),
        15754,
        "Treatment delivered night orders",
    )
    require_close(
        treatment["orders_per_assigned_user"],
        0.74671,
        "Treatment orders per assigned user",
        tolerance=0.000005,
    )
    require_close(
        control["orders_per_assigned_user"],
        0.65013,
        "Control orders per assigned user",
        tolerance=0.000005,
    )
    require_close(
        treatment["scenario_a_contribution_per_assigned_user_inr"],
        27.8211,
        "Treatment Scenario A contribution per assigned user",
        tolerance=0.00005,
    )
    require_close(
        control["scenario_a_contribution_per_assigned_user_inr"],
        40.2984,
        "Control Scenario A contribution per assigned user",
        tolerance=0.00005,
    )
    require_close(
        treatment["scenario_a_contribution_difference_per_assigned_user_inr"],
        -12.4774,
        "Scenario A contribution difference per assigned user",
        tolerance=0.00005,
    )
    require_close(
        treatment["scenario_a_arm_level_impact_inr"],
        -263247.90,
        "Scenario A arm-level impact",
    )
    require_close(
        treatment["night_order_lift_pct_vs_control"],
        14.85,
        "Night order lift",
        tolerance=0.005,
    )


def write_readme() -> None:
    readme = """# Zippto Night Owl v1.1 Power BI Data

This folder contains dashboard-ready CSV exports generated by
`scripts/prepare_powerbi_data.py`. The exports use the processed datasets,
`cost_sheet.json`, and the verified analytical definitions in the project reports.

## Exported CSV files

- `executive_kpis.csv`: Night vs Day since-launch KPIs. Includes delivered orders,
  gross GMV, refunds, AOV, Variable Contribution, and Operating/Net Contribution
  for Scenarios A, B, and C.
- `city_profitability.csv`: Night and Day performance by city, with post-fixed
  Operating/Net Contribution for each refund scenario.
- `store_performance.csv`: Night-enabled store performance, including orders per
  store-night, Scenario A/B/C contribution, and the Scenario A fixed-cost
  break-even comparison.
- `daily_trends.csv`: Daily Night and Day order volume, GMV, refunds, and
  contribution from the since-launch window.
- `free_delivery_experiment.csv`: Treatment vs control assigned-user counts,
  delivered Night orders per assigned user, and Scenario A/B/C contribution per
  assigned user.

## Methodology

- Since-launch window: `2026-09-28 00:00:00+05:30` through
  `2026-11-22 23:59:33+05:30`.
- Night: IST hour `00:00-03:59`; Day: IST hour `04:00-23:59`.
- Scenario A: literal `cost_sheet.json` formula, without refund adjustment.
- Scenario B: 22% goods-margin adjustment for linked refund GMV.
- Scenario C: full linked refund GMV deduction.
- Operating/Net Contribution = Variable Contribution minus night-store fixed
  costs. Night fixed cost is `₹2,300` per night-enabled store per calendar night.

The script validates the exported totals against the verified Report 04 and
Report 11 figures before writing any CSV.
"""
    (POWERBI_DIR / "README.md").write_text(readme, encoding="utf-8")


def main() -> None:
    orders, refunds, stores, cost_hr, cost_sheet = load_inputs()
    deliv = enrich_delivered_orders(
        orders,
        refunds,
        stores,
        cost_hr,
        cost_sheet,
    )
    n_nights, _ = compute_store_night_calendar(deliv, stores)
    since_launch = deliv[deliv["is_since_launch"]].copy()

    night_cost_per_store_night = float(
        cost_sheet["night_store_cost_per_store_per_night_inr"]
    )
    total_night_stores = int(stores["night_enabled"].sum())
    total_night_fixed_cost = (
        total_night_stores * n_nights * night_cost_per_store_night
    )

    executive = build_executive_kpis(
        since_launch,
        total_night_fixed_cost,
    )
    city = build_city_profitability(
        since_launch,
        stores,
        n_nights,
        night_cost_per_store_night,
    )
    store = build_store_performance(
        since_launch,
        stores,
        n_nights,
        night_cost_per_store_night,
    )
    daily = build_daily_trends(
        since_launch,
        total_night_stores,
        night_cost_per_store_night,
    )
    assignments = pd.read_csv(
        ROOT_DIR / "data" / "processed" / "experiment_assignment_cleaned.csv"
    )
    customers = pd.read_csv(
        ROOT_DIR / "data" / "processed" / "customers_cleaned.csv"
    )
    experiment = build_experiment_output(since_launch, assignments)
    order_fact = build_order_fact(since_launch, assignments)
    experiment_users = build_experiment_user_fact(assignments, customers)
    dimensions = build_dimension_tables(order_fact, stores, experiment_users)
    cost_fact = build_night_store_night_cost_fact(
        stores,
        n_nights,
        night_cost_per_store_night,
    )

    validate_outputs(executive, city, store, daily, experiment)
    validate_m5_outputs(
        order_fact,
        experiment_users,
        cost_fact,
        dimensions,
    )

    POWERBI_DIR.mkdir(parents=True, exist_ok=True)
    executive.to_csv(POWERBI_DIR / "executive_kpis.csv", index=False)
    city.to_csv(POWERBI_DIR / "city_profitability.csv", index=False)
    store.to_csv(POWERBI_DIR / "store_performance.csv", index=False)
    daily.to_csv(POWERBI_DIR / "daily_trends.csv", index=False)
    experiment.to_csv(
        POWERBI_DIR / "free_delivery_experiment.csv",
        index=False,
    )
    order_fact.to_csv(POWERBI_DIR / "order_fact.csv", index=False)
    experiment_users.to_csv(
        POWERBI_DIR / "experiment_user_fact.csv",
        index=False,
    )
    cost_fact.to_csv(
        POWERBI_DIR / "night_store_night_cost_fact.csv",
        index=False,
    )
    for table_name, table in dimensions.items():
        table.to_csv(POWERBI_DIR / f"{table_name}.csv", index=False)
    write_readme()

    print("Power BI data exports created in:", POWERBI_DIR)


if __name__ == "__main__":
    main()
