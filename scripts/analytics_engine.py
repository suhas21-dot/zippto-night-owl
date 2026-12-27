"""
Zippto Night Owl v1.1 — Reusable Python Analytics Engine

Reads the cleaned datasets from data/processed/ and cost_sheet.json,
computes full-period (16 weeks) and since-launch (>= 2026-09-28 00:00 IST)
financial metrics across Night vs. Day, Cities, and Stores, and outputs:
  - reports/04_financial_summary.csv (structured summary table)
  - stdout JSON summary for verification and reporting

Does NOT modify any original or processed datasets.
"""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
REPORTS_DIR = ROOT_DIR / "reports"

LAUNCH_TS_IST = pd.Timestamp("2026-09-28 00:00:00+05:30")


def load_inputs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    """Load cleaned datasets and cost configuration."""
    orders = pd.read_csv(PROCESSED_DIR / "orders_cleaned.csv", low_memory=False)
    refunds = pd.read_csv(PROCESSED_DIR / "refunds_cleaned.csv", low_memory=False)
    stores = pd.read_csv(PROCESSED_DIR / "stores_cleaned.csv", low_memory=False)
    cost_hr = pd.read_csv(PROCESSED_DIR / "cost_rider_by_hour_cleaned.csv", low_memory=False)
    with open(ROOT_DIR / "cost_sheet.json", "r", encoding="utf-8") as f:
        cost_sheet = json.load(f)

    orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"])
    orders["ist_hour"] = orders["created_at_ist"].dt.hour
    orders["ist_date"] = orders["created_at_ist"].dt.date
    orders["segment"] = orders["ist_hour"].map(lambda h: "Night" if h < 4 else "Day")
    orders["is_since_launch"] = orders["created_at_ist"] >= LAUNCH_TS_IST

    return orders, refunds, stores, cost_hr, cost_sheet


def enrich_delivered_orders(
    orders: pd.DataFrame,
    refunds: pd.DataFrame,
    stores: pd.DataFrame,
    cost_hr: pd.DataFrame,
    cost_sheet: dict,
) -> pd.DataFrame:
    """
    Filter to DELIVERED orders and attach:
      - night_enabled flag from stores
      - hourly rider cost from cost_rider_by_hour_cleaned.csv (by IST hour)
      - 1:1 linked refund_gmv (0.0 for non-refunded orders; negative for refunded)
      - unit economics columns
    """
    deliv = orders[orders["status"] == "DELIVERED"].copy()

    # Attach store night_enabled
    deliv = deliv.merge(stores[["store_id", "night_enabled"]], on="store_id", how="left")
    assert deliv["night_enabled"].notna().all(), "Missing store night_enabled!"

    # Attach rider cost by actual IST hour
    hr_map = dict(zip(cost_hr["hour"], cost_hr["rider_cost_per_order"]))
    deliv["rider_cost"] = deliv["ist_hour"].map(hr_map)
    assert deliv["rider_cost"].notna().all(), "Missing hourly rider cost!"

    # Attach 1:1 refund_gmv (negative) linked by normalized order_id
    ref_map = dict(zip(refunds["order_id"], refunds["refund_gmv"]))
    deliv["refund_gmv"] = deliv["order_id"].map(ref_map).fillna(0.0)
    deliv["is_refunded"] = deliv["order_id"].isin(ref_map)

    margin_rate = float(cost_sheet["gross_margin_on_goods"])
    pkg_cost = float(cost_sheet["packaging_cost_per_order"])

    deliv["net_gmv"] = deliv["gmv"] + deliv["refund_gmv"]
    deliv["gross_margin_goods"] = margin_rate * (deliv["gmv"] - deliv["discount"])
    deliv["net_revenue_gross"] = deliv["gross_margin_goods"] + deliv["delivery_fee"]
    deliv["packaging_cost"] = pkg_cost
    deliv["variable_cost"] = deliv["rider_cost"] + deliv["packaging_cost"]

    # Alternative refund treatments for contribution margin before store fixed cost
    deliv["var_cm_scen_a_gross"] = deliv["net_revenue_gross"] - deliv["variable_cost"]
    deliv["var_cm_scen_b_margin_adj"] = (
        margin_rate * (deliv["gmv"] + deliv["refund_gmv"] - deliv["discount"])
        + deliv["delivery_fee"]
        - deliv["variable_cost"]
    )
    deliv["var_cm_scen_c_full_refund"] = deliv["var_cm_scen_a_gross"] + deliv["refund_gmv"]

    deliv["is_on_time"] = deliv["delivered_minutes"] <= deliv["promised_minutes"]
    return deliv


def compute_store_night_calendar(deliv: pd.DataFrame, stores: pd.DataFrame) -> tuple[int, pd.DataFrame]:
    """
    Build the exact post-launch store-night calendar (16 night-enabled stores x actual calendar nights)
    including store-nights with zero orders.
    """
    sl = deliv[deliv["is_since_launch"]]
    min_date = LAUNCH_TS_IST.date()
    max_date = sl["ist_date"].max()
    all_nights = pd.date_range(min_date, max_date, freq="D").date
    n_nights = len(all_nights)

    night_stores = stores[stores["night_enabled"]][["store_id", "city"]].copy()
    grid = (
        night_stores.assign(_k=1)
        .merge(pd.DataFrame({"ist_date": all_nights, "_k": 1}), on="_k")
        .drop(columns=["_k"])
    )

    sl_night_counts = (
        sl[sl["segment"] == "Night"]
        .groupby(["store_id", "ist_date"], as_index=False)
        .agg(night_orders=("order_id", "count"))
    )
    grid = grid.merge(sl_night_counts, on=["store_id", "ist_date"], how="left")
    grid["night_orders"] = grid["night_orders"].fillna(0).astype(int)
    return n_nights, grid


def summarize_group(
    df: pd.DataFrame,
    period_label: str,
    group_type: str,
    group_name: str,
    segment_label: str,
    night_store_fixed_cost: float,
) -> dict:
    """Aggregate financial and operational metrics for a slice of delivered orders."""
    n = int(len(df))
    gmv = float(df["gmv"].sum())
    refund_gmv = float(df["refund_gmv"].sum())  # negative
    net_gmv = float(df["net_gmv"].sum())
    discount = float(df["discount"].sum())
    gross_margin_goods = float(df["gross_margin_goods"].sum())
    delivery_fee = float(df["delivery_fee"].sum())
    net_rev_gross = float(df["net_revenue_gross"].sum())
    rider_cost = float(df["rider_cost"].sum())
    pkg_cost = float(df["packaging_cost"].sum())
    var_cost = float(df["variable_cost"].sum())

    cm_a = float(df["var_cm_scen_a_gross"].sum()) - night_store_fixed_cost
    cm_b = float(df["var_cm_scen_b_margin_adj"].sum()) - night_store_fixed_cost
    cm_c = float(df["var_cm_scen_c_full_refund"].sum()) - night_store_fixed_cost

    return {
        "period": period_label,
        "group_type": group_type,
        "group_name": group_name,
        "segment": segment_label,
        "delivered_orders": n,
        "refunded_orders": int(df["is_refunded"].sum()),
        "gross_gmv": round(gmv, 2),
        "refund_gmv": round(refund_gmv, 2),
        "net_gmv": round(net_gmv, 2),
        "discount": round(discount, 2),
        "gross_margin_goods": round(gross_margin_goods, 2),
        "delivery_fee_income": round(delivery_fee, 2),
        "net_revenue_gross": round(net_rev_gross, 2),
        "rider_cost": round(rider_cost, 2),
        "packaging_cost": round(pkg_cost, 2),
        "variable_cost": round(var_cost, 2),
        "night_store_fixed_cost": round(night_store_fixed_cost, 2),
        "cm_scen_a_gross": round(cm_a, 2),
        "cm_per_order_scen_a": round(cm_a / n, 2) if n else None,
        "cm_scen_b_margin_adj": round(cm_b, 2),
        "cm_per_order_scen_b": round(cm_b / n, 2) if n else None,
        "cm_scen_c_full_refund": round(cm_c, 2),
        "cm_per_order_scen_c": round(cm_c / n, 2) if n else None,
        "aov_gross": round(gmv / n, 2) if n else None,
        "on_time_pct": round(float(df["is_on_time"].mean() * 100), 2) if n else None,
        "refund_rate_pct": round(abs(refund_gmv) / gmv * 100, 2) if gmv else None,
    }


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    orders, refunds, stores, cost_hr, cost_sheet = load_inputs()
    deliv = enrich_delivered_orders(orders, refunds, stores, cost_hr, cost_sheet)

    n_nights, store_night_grid = compute_store_night_calendar(deliv, stores)
    night_cost_per_store_night = float(cost_sheet["night_store_cost_per_store_per_night_inr"])
    total_night_stores = int(stores["night_enabled"].sum())
    total_night_fixed_cost = total_night_stores * n_nights * night_cost_per_store_night

    rows = []

    # 1. Full 16-week period & Since-launch overall / Night / Day
    for period_label, p_df in [("all_16_weeks", deliv), ("since_launch", deliv[deliv["is_since_launch"]])]:
        for seg in ["All", "Night", "Day"]:
            s_df = p_df if seg == "All" else p_df[p_df["segment"] == seg]
            # Night delivery launched 2026-09-28; night store fixed cost applies to Night since launch
            fixed_cost = total_night_fixed_cost if seg in ("All", "Night") else 0.0
            rows.append(summarize_group(s_df, period_label, "Overall", "All", seg, fixed_cost))

    # 2. City-wise profitability (since launch, All / Night / Day)
    sl = deliv[deliv["is_since_launch"]]
    city_night_stores = stores[stores["night_enabled"]].groupby("city")["store_id"].nunique().to_dict()
    for city in sorted(stores["city"].unique()):
        c_df = sl[sl["city"] == city]
        c_fixed = city_night_stores.get(city, 0) * n_nights * night_cost_per_store_night
        for seg in ["All", "Night", "Day"]:
            s_df = c_df if seg == "All" else c_df[c_df["segment"] == seg]
            fixed_cost = c_fixed if seg in ("All", "Night") else 0.0
            rows.append(summarize_group(s_df, "since_launch", "City", city, seg, fixed_cost))

    # 3. Store-wise profitability (since launch, All / Night / Day)
    for _, st_row in stores.sort_values(["city", "store_id"]).iterrows():
        sid = st_row["store_id"]
        n_en = bool(st_row["night_enabled"])
        st_df = sl[sl["store_id"] == sid]
        st_fixed = (n_nights * night_cost_per_store_night) if n_en else 0.0
        for seg in ["All", "Night", "Day"]:
            s_df = st_df if seg == "All" else st_df[st_df["segment"] == seg]
            fixed_cost = st_fixed if (n_en and seg in ("All", "Night")) else 0.0
            rows.append(summarize_group(s_df, "since_launch", "Store", sid, seg, fixed_cost))

    summary_df = pd.DataFrame(rows)
    summary_df.to_csv(REPORTS_DIR / "04_financial_summary.csv", index=False)

    # Status separation summary (Delivered vs Cancelled vs Linked Refunds)
    status_summary = []
    for period_label, mask in [("all_16_weeks", pd.Series(True, index=orders.index)), ("since_launch", orders["is_since_launch"])]:
        sub = orders[mask]
        for st in ["DELIVERED", "CANCELLED"]:
            st_sub = sub[sub["status"] == st]
            status_summary.append({
                "period": period_label,
                "status": st,
                "rows": int(len(st_sub)),
                "gross_gmv": round(float(st_sub["gmv"].sum()), 2),
            })

    # Reconciliations
    sl_overall_night = summary_df[(summary_df["period"] == "since_launch") & (summary_df["group_type"] == "Overall") & (summary_df["segment"] == "Night")].iloc[0]
    sl_cities_night = summary_df[(summary_df["period"] == "since_launch") & (summary_df["group_type"] == "City") & (summary_df["segment"] == "Night")]
    sl_stores_all = summary_df[(summary_df["period"] == "since_launch") & (summary_df["group_type"] == "Store") & (summary_df["segment"] == "All")]
    sl_overall_all = summary_df[(summary_df["period"] == "since_launch") & (summary_df["group_type"] == "Overall") & (summary_df["segment"] == "All")].iloc[0]

    assert int(sl_cities_night["delivered_orders"].sum()) == int(sl_overall_night["delivered_orders"])
    assert abs(float(sl_cities_night["cm_scen_a_gross"].sum()) - float(sl_overall_night["cm_scen_a_gross"])) < 0.1
    assert int(sl_stores_all["delivered_orders"].sum()) == int(sl_overall_all["delivered_orders"])
    assert abs(float(sl_stores_all["cm_scen_a_gross"].sum()) - float(sl_overall_all["cm_scen_a_gross"])) < 0.2
    assert len(store_night_grid) == total_night_stores * n_nights

    output = {
        "n_nights_since_launch": n_nights,
        "night_enabled_stores": total_night_stores,
        "total_store_nights_grid": int(len(store_night_grid)),
        "zero_order_store_nights": int((store_night_grid["night_orders"] == 0).sum()),
        "total_night_store_fixed_cost": total_night_fixed_cost,
        "refund_linkage_verified": {
            "total_refunds": int(len(refunds)),
            "linked_delivered_orders": int(deliv["is_refunded"].sum()),
            "total_refund_gmv": round(float(refunds["refund_gmv"].sum()), 2),
        },
        "status_separation": status_summary,
        "overall_rows": summary_df[summary_df["group_type"] == "Overall"].to_dict(orient="records"),
        "city_since_launch_night": sl_cities_night.to_dict(orient="records"),
        "city_since_launch_all": summary_df[(summary_df["period"] == "since_launch") & (summary_df["group_type"] == "City") & (summary_df["segment"] == "All")].to_dict(orient="records"),
    }
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
