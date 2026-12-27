from __future__ import annotations

from dataclasses import dataclass
import json
import logging
from pathlib import Path
import time
from typing import Any

import pandas as pd
import streamlit as st


logger = logging.getLogger("zippto.performance")
PROJECT_ROOT = Path(__file__).resolve().parents[2]
POWERBI_DATA = PROJECT_ROOT / "powerbi_data"
PROCESSED_DATA = PROJECT_ROOT / "data" / "processed"
REJECTED_DATA = PROJECT_ROOT / "data" / "rejected"


@dataclass(frozen=True)
class DashboardData:
    cost_sheet: dict
    executive_kpis: pd.DataFrame
    city_profitability: pd.DataFrame
    store_performance: pd.DataFrame
    daily_trends: pd.DataFrame
    order_fact: pd.DataFrame
    store_dim: pd.DataFrame
    cost_fact: pd.DataFrame
    financial_summary: pd.DataFrame


@dataclass(frozen=True)
class ExperimentData(DashboardData):
    cleaned_orders: pd.DataFrame
    assignments: pd.DataFrame
    customers: pd.DataFrame


@dataclass(frozen=True)
class ProjectData(ExperimentData):
    cleaned_orders: pd.DataFrame
    raw_orders: pd.DataFrame
    refunds: pd.DataFrame
    stores: pd.DataFrame
    rider_costs: pd.DataFrame
    duplicate_log: pd.DataFrame
    experiment_summary: pd.DataFrame
    experiment_day_orders: pd.DataFrame


def _read_csv(
    path: Path,
    usecols: list[str] | None = None,
) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Required data file missing: {path}")
    return pd.read_csv(path, low_memory=False, usecols=usecols)


def _parse_date(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, errors="raise").dt.normalize()


def _dashboard_paths() -> tuple[Path, ...]:
    return (
        PROJECT_ROOT / "cost_sheet.json",
        POWERBI_DATA / "executive_kpis.csv",
        POWERBI_DATA / "city_profitability.csv",
        POWERBI_DATA / "store_performance.csv",
        POWERBI_DATA / "daily_trends.csv",
        POWERBI_DATA / "order_fact.csv",
        POWERBI_DATA / "store_dim.csv",
        POWERBI_DATA / "night_store_night_cost_fact.csv",
        PROJECT_ROOT / "reports" / "04_financial_summary.csv",
    )


def _experiment_paths() -> tuple[Path, ...]:
    return (
        PROCESSED_DATA / "orders_cleaned.csv",
        PROCESSED_DATA / "experiment_assignment_cleaned.csv",
        PROCESSED_DATA / "customers_cleaned.csv",
    )


def _assignment_paths() -> tuple[Path, ...]:
    return (
        PROCESSED_DATA / "experiment_assignment_cleaned.csv",
        PROCESSED_DATA / "customers_cleaned.csv",
    )


def _audit_paths() -> tuple[Path, ...]:
    return (
        PROJECT_ROOT / "orders.csv",
        PROCESSED_DATA / "refunds_cleaned.csv",
        PROCESSED_DATA / "stores_cleaned.csv",
        PROCESSED_DATA / "cost_rider_by_hour_cleaned.csv",
        REJECTED_DATA / "orders_duplicates_excluded.csv",
        POWERBI_DATA / "free_delivery_experiment.csv",
        POWERBI_DATA / "experiment_day_orders_per_user.csv",
    )


def _source_signature(
    paths: tuple[Path, ...],
) -> tuple[tuple[str, int, int], ...]:
    signature = []
    for path in paths:
        if not path.exists():
            raise FileNotFoundError(f"Required data file missing: {path}")
        stat = path.stat()
        signature.append((str(path), stat.st_size, stat.st_mtime_ns))
    return tuple(signature)


def project_data_signature(
    include_experiment: bool = False,
    include_audit: bool = False,
) -> tuple[tuple[str, int, int], ...]:
    paths = _dashboard_paths()
    if include_experiment or include_audit:
        paths += _experiment_paths()
    if include_audit:
        paths += _audit_paths()
    return _source_signature(paths)


def _date_bound(value: Any, series: pd.Series) -> pd.Timestamp:
    bound = pd.Timestamp(value)
    series_tz = getattr(series.dt, "tz", None)
    if series_tz is not None:
        if bound.tz is None:
            bound = bound.tz_localize("Asia/Kolkata")
        else:
            bound = bound.tz_convert("Asia/Kolkata")
    elif bound.tz is not None:
        bound = bound.tz_localize(None)
    return bound.normalize()


def _build_all_period_order_fact(
    cleaned_orders: pd.DataFrame,
    refunds: pd.DataFrame,
    assignments: pd.DataFrame,
    stores: pd.DataFrame,
    rider_costs: pd.DataFrame,
    cost_sheet: dict,
) -> pd.DataFrame:
    all_period = cleaned_orders[
        cleaned_orders["status"] == "DELIVERED"
    ].copy()
    all_period["created_at_ist"] = pd.to_datetime(
        all_period["created_at_ist"], errors="raise"
    )
    all_period["order_date"] = all_period["created_at_ist"].dt.normalize()
    all_period["ist_hour"] = all_period["created_at_ist"].dt.hour
    all_period["hour_band"] = all_period["ist_hour"].map(
        lambda hour: "Night" if hour < 4 else "Day"
    )
    all_period["is_since_launch"] = (
        all_period["created_at_ist"]
        >= pd.Timestamp("2026-09-28 00:00:00+05:30")
    )

    refund_map = refunds.groupby("order_id")["refund_gmv"].sum()
    all_period["refund_gmv"] = (
        all_period["order_id"].map(refund_map).fillna(0.0)
    )
    all_period["net_gmv"] = all_period["gmv"] + all_period["refund_gmv"]

    assignment_map = assignments.set_index("customer_id")[
        "experiment_group"
    ]
    all_period["experiment_group"] = all_period["customer_id"].map(
        assignment_map
    )
    if all_period["experiment_group"].isna().any():
        raise ValueError("All-period order fact contains missing experiment groups.")

    store_city = stores.set_index("store_id")["city"].to_dict()
    all_period["city"] = all_period["store_id"].map(store_city)
    if all_period["city"].isna().any():
        raise ValueError("All-period order fact contains unmapped stores.")

    rider_map = rider_costs.set_index("hour")["rider_cost_per_order"]
    all_period["rider_cost"] = all_period["ist_hour"].map(rider_map)
    all_period["packaging_cost"] = float(
        cost_sheet["packaging_cost_per_order"]
    )
    all_period["variable_cost"] = (
        all_period["rider_cost"] + all_period["packaging_cost"]
    )
    margin_rate = float(cost_sheet["gross_margin_on_goods"])
    all_period["variable_contribution_scen_a"] = (
        margin_rate * (all_period["gmv"] - all_period["discount"])
        + all_period["delivery_fee"]
        - all_period["variable_cost"]
    )
    all_period["variable_contribution_scen_b"] = (
        all_period["variable_contribution_scen_a"]
        - margin_rate * all_period["refund_gmv"].abs()
    )
    all_period["variable_contribution_scen_c"] = (
        all_period["variable_contribution_scen_a"]
        - all_period["refund_gmv"].abs()
    )

    all_period["is_on_time"] = (
        all_period["delivered_minutes"]
        <= all_period["promised_minutes"]
    )
    all_period["delivered_orders"] = 1
    all_period["refunded_orders"] = all_period["order_id"].isin(
        refunds["order_id"]
    ).astype(int)

    period_start = pd.Timestamp(
        "2026-08-03", tz="Asia/Kolkata"
    ).normalize()
    all_period["week_start"] = all_period["order_date"].map(
        lambda date: period_start
        + pd.Timedelta(days=((date - period_start).days // 7) * 7)
    )
    all_period["week_label"] = all_period["week_start"].map(
        lambda week_start: (
            f"W{((week_start - period_start).days // 7) + 1:02d} "
            f"{week_start.strftime('%d %b')}–"
            f"{(week_start + pd.Timedelta(days=6)).strftime('%d %b')}"
        )
    )

    return all_period[
        [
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
            "variable_contribution_scen_a",
            "variable_contribution_scen_b",
            "variable_contribution_scen_c",
            "is_on_time",
            "delivered_orders",
            "refunded_orders",
            "is_since_launch",
        ]
    ].rename(columns={"ist_hour": "hour"})


def _read_dashboard_data() -> DashboardData:
    started = time.perf_counter()
    cost_sheet_path = PROJECT_ROOT / "cost_sheet.json"
    cost_sheet = json.loads(cost_sheet_path.read_text(encoding="utf-8"))
    executive_kpis = _read_csv(POWERBI_DATA / "executive_kpis.csv")
    city_profitability = _read_csv(POWERBI_DATA / "city_profitability.csv")
    store_performance = _read_csv(POWERBI_DATA / "store_performance.csv")
    daily_trends = _read_csv(POWERBI_DATA / "daily_trends.csv")
    order_fact = _read_csv(POWERBI_DATA / "order_fact.csv")
    store_dim = _read_csv(POWERBI_DATA / "store_dim.csv")
    cost_fact = _read_csv(
        POWERBI_DATA / "night_store_night_cost_fact.csv"
    )
    financial_summary = _read_csv(
        PROJECT_ROOT / "reports" / "04_financial_summary.csv"
    )

    order_fact["order_date"] = _parse_date(order_fact["order_date"])
    order_fact["week_start"] = _parse_date(order_fact["week_start"])
    cost_fact["night_date"] = _parse_date(cost_fact["night_date"])
    cost_fact["week_start"] = _parse_date(cost_fact["week_start"])

    logger.info(
        "performance.cache_build component=dashboard_data seconds=%.3f",
        time.perf_counter() - started,
    )
    return DashboardData(
        cost_sheet=cost_sheet,
        executive_kpis=executive_kpis,
        city_profitability=city_profitability,
        store_performance=store_performance,
        daily_trends=daily_trends,
        order_fact=order_fact,
        store_dim=store_dim,
        cost_fact=cost_fact,
        financial_summary=financial_summary,
    )


@st.cache_data(show_spinner="Loading dashboard data...")
def _load_dashboard_data_cached(
    source_signature: tuple[tuple[str, int, int], ...],
) -> DashboardData:
    logger.debug("Loading dashboard sources: %d", len(source_signature))
    return _read_dashboard_data()


def load_dashboard_data() -> DashboardData:
    started = time.perf_counter()
    data = _load_dashboard_data_cached(
        _source_signature(_dashboard_paths())
    )
    logger.info(
        "performance.data_access component=dashboard_data seconds=%.3f",
        time.perf_counter() - started,
    )
    return data


def _read_experiment_data() -> tuple[
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
]:
    cleaned_orders = _read_csv(
        PROCESSED_DATA / "orders_cleaned.csv",
        usecols=["customer_id", "status", "created_at_ist"],
    )
    cleaned_orders["created_at_ist"] = pd.to_datetime(
        cleaned_orders["created_at_ist"], errors="raise"
    )
    assignments = _read_csv(
        PROCESSED_DATA / "experiment_assignment_cleaned.csv"
    )
    customers = _read_csv(PROCESSED_DATA / "customers_cleaned.csv")
    return cleaned_orders, assignments, customers


def _read_project_cleaned_orders() -> pd.DataFrame:
    cleaned_orders = _read_csv(
        PROCESSED_DATA / "orders_cleaned.csv",
        usecols=[
            "order_id",
            "customer_id",
            "city",
            "status",
            "created_at_ist",
            "gmv",
            "delivered_minutes",
            "promised_minutes",
        ],
    )
    cleaned_orders["created_at_ist"] = pd.to_datetime(
        cleaned_orders["created_at_ist"], errors="raise"
    )
    return cleaned_orders


@st.cache_data(show_spinner="Loading experiment data...")
def _load_experiment_data_cached(
    source_signature: tuple[tuple[str, int, int], ...],
) -> ExperimentData:
    logger.debug(
        "Loading experiment sources: %d", len(source_signature)
    )
    started = time.perf_counter()
    dashboard = load_dashboard_data()
    cleaned_orders, assignments, customers = _read_experiment_data()
    logger.info(
        "performance.cache_build component=experiment_data seconds=%.3f",
        time.perf_counter() - started,
    )
    return ExperimentData(
        cost_sheet=dashboard.cost_sheet,
        executive_kpis=dashboard.executive_kpis,
        city_profitability=dashboard.city_profitability,
        store_performance=dashboard.store_performance,
        daily_trends=dashboard.daily_trends,
        order_fact=dashboard.order_fact,
        store_dim=dashboard.store_dim,
        cost_fact=dashboard.cost_fact,
        financial_summary=dashboard.financial_summary,
        cleaned_orders=cleaned_orders,
        assignments=assignments,
        customers=customers,
    )


def load_experiment_data() -> ExperimentData:
    started = time.perf_counter()
    data = _load_experiment_data_cached(
        _source_signature(_dashboard_paths() + _assignment_paths())
    )
    logger.info(
        "performance.data_access component=experiment_data seconds=%.3f",
        time.perf_counter() - started,
    )
    return data


def _read_audit_data() -> tuple[
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
]:
    raw_orders = _read_csv(PROJECT_ROOT / "orders.csv")
    refunds = _read_csv(PROCESSED_DATA / "refunds_cleaned.csv")
    stores = _read_csv(PROCESSED_DATA / "stores_cleaned.csv")
    rider_costs = _read_csv(
        PROCESSED_DATA / "cost_rider_by_hour_cleaned.csv"
    )
    duplicate_log = _read_csv(
        REJECTED_DATA / "orders_duplicates_excluded.csv"
    )
    experiment_summary = _read_csv(
        POWERBI_DATA / "free_delivery_experiment.csv"
    )
    experiment_day_orders = _read_csv(
        POWERBI_DATA / "experiment_day_orders_per_user.csv"
    )
    refunds["orig_order_created_at_ist"] = pd.to_datetime(
        refunds["orig_order_created_at_ist"], errors="raise"
    )
    return (
        raw_orders,
        refunds,
        stores,
        rider_costs,
        duplicate_log,
        experiment_summary,
        experiment_day_orders,
    )


@st.cache_data(show_spinner="Loading audit data...")
def _load_project_data_cached(
    source_signature: tuple[tuple[str, int, int], ...],
) -> ProjectData:
    started = time.perf_counter()
    experiment = load_experiment_data()
    cleaned_orders = _read_project_cleaned_orders()
    (
        raw_orders,
        refunds,
        stores,
        rider_costs,
        duplicate_log,
        experiment_summary,
        experiment_day_orders,
    ) = _read_audit_data()
    logger.info(
        "performance.cache_build component=audit_data seconds=%.3f "
        "source_count=%d",
        time.perf_counter() - started,
        len(source_signature),
    )
    return ProjectData(
        cost_sheet=experiment.cost_sheet,
        executive_kpis=experiment.executive_kpis,
        city_profitability=experiment.city_profitability,
        store_performance=experiment.store_performance,
        daily_trends=experiment.daily_trends,
        order_fact=experiment.order_fact,
        store_dim=experiment.store_dim,
        cost_fact=experiment.cost_fact,
        financial_summary=experiment.financial_summary,
        cleaned_orders=cleaned_orders,
        assignments=experiment.assignments,
        customers=experiment.customers,
        raw_orders=raw_orders,
        refunds=refunds,
        stores=stores,
        rider_costs=rider_costs,
        duplicate_log=duplicate_log,
        experiment_summary=experiment_summary,
        experiment_day_orders=experiment_day_orders,
    )


def load_project_data() -> ProjectData:
    started = time.perf_counter()
    data = _load_project_data_cached(
        _source_signature(
            _dashboard_paths() + _experiment_paths() + _audit_paths()
        )
    )
    logger.info(
        "performance.data_access component=audit_data seconds=%.3f",
        time.perf_counter() - started,
    )
    return data


def _read_all_period_order_fact() -> pd.DataFrame:
    started = time.perf_counter()
    frame = _read_csv(POWERBI_DATA / "all_period_order_fact.csv")
    frame["order_date"] = _parse_date(frame["order_date"])
    frame["week_start"] = _parse_date(frame["week_start"])
    logger.info(
        "performance.cache_build component=all_period_order_fact seconds=%.3f",
        time.perf_counter() - started,
    )
    return frame


@st.cache_data(show_spinner="Loading all-period orders...")
def _load_all_period_order_fact_cached(
    source_signature: tuple[tuple[str, int, int], ...],
) -> pd.DataFrame:
    logger.debug("Loading all-period sources: %d", len(source_signature))
    return _read_all_period_order_fact()


def load_all_period_order_fact() -> pd.DataFrame:
    started = time.perf_counter()
    path = POWERBI_DATA / "all_period_order_fact.csv"
    frame = _load_all_period_order_fact_cached(
        _source_signature((path,))
    )
    logger.info(
        "performance.data_access component=all_period_order_fact seconds=%.3f",
        time.perf_counter() - started,
    )
    return frame


def filter_order_fact(
    order_fact: pd.DataFrame,
    city: str = "All",
    hour_band: str = "All",
    week_label: str = "All",
    experiment_group: str = "All",
    store_id: str = "All",
    date_range: tuple[pd.Timestamp, pd.Timestamp] | None = None,
) -> pd.DataFrame:
    mask = pd.Series(True, index=order_fact.index)
    if city != "All":
        mask &= order_fact["city"] == city
    if hour_band != "All":
        mask &= order_fact["hour_band"] == hour_band
    if week_label != "All":
        mask &= order_fact["week_label"] == week_label
    if experiment_group != "All":
        if "is_since_launch" in order_fact.columns:
            mask &= order_fact["is_since_launch"]
        mask &= order_fact["experiment_group"] == experiment_group
    if store_id != "All":
        mask &= order_fact["store_id"] == store_id
    if date_range:
        start, end = date_range
        start = _date_bound(start, order_fact["order_date"])
        end = _date_bound(end, order_fact["order_date"])
        mask &= order_fact["order_date"].between(start, end)
    return order_fact.loc[mask].copy()


def filter_cost_fact(
    cost_fact: pd.DataFrame,
    store_dim: pd.DataFrame,
    city: str = "All",
    hour_band: str = "All",
    week_label: str = "All",
    store_id: str = "All",
    date_range: tuple[pd.Timestamp, pd.Timestamp] | None = None,
) -> pd.DataFrame:
    filtered = cost_fact.merge(
        store_dim[["store_id", "city"]],
        on="store_id",
        how="left",
        validate="many_to_one",
    )
    if filtered["city"].isna().any():
        raise ValueError("Cost fact contains an unmapped store_id.")
    if city != "All":
        filtered = filtered[filtered["city"] == city]
    if hour_band != "All":
        filtered = filtered[filtered["hour_band"] == hour_band]
    if week_label != "All":
        filtered = filtered[filtered["week_label"] == week_label]
    if store_id != "All":
        filtered = filtered[filtered["store_id"] == store_id]
    if date_range:
        start, end = date_range
        start = _date_bound(start, filtered["night_date"])
        end = _date_bound(end, filtered["night_date"])
        filtered = filtered[
            (filtered["night_date"] >= start)
            & (filtered["night_date"] <= end)
        ]
    return filtered


def apply_global_filters(
    data: DashboardData,
    filters: dict,
) -> tuple[pd.DataFrame, pd.DataFrame, float | None]:
    period_fact = (
        load_all_period_order_fact()
        if filters["analysis_period"] == "All 16 weeks"
        else data.order_fact
    )
    filtered_orders = filter_order_fact(
        period_fact,
        city=filters["city"],
        hour_band=filters["hour_band"],
        week_label=filters["week"],
        experiment_group=filters["experiment_group"],
        store_id=filters["store"],
        date_range=filters["date_range"],
    )
    filtered_cost = filter_cost_fact(
        data.cost_fact,
        data.store_dim,
        city=filters["city"],
        hour_band=filters["hour_band"],
        week_label=filters["week"],
        store_id=filters["store"],
        date_range=filters["date_range"],
    )

    fixed_cost: float | None
    if filters["experiment_group"] != "All":
        fixed_cost = None
    elif filters["hour_band"] == "Day":
        fixed_cost = 0.0
    else:
        fixed_cost = float(filtered_cost["fixed_cost_inr"].sum())

    return filtered_orders, filtered_cost, fixed_cost
