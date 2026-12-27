"""
Zippto Night Owl v1.1 — Reproducible Data Cleaning Pipeline

Reads the raw datasets from the project root (read-only; never modifies originals),
applies deterministic cleaning rules, and writes:
  - data/processed/ : cleaned analytical datasets
  - data/rejected/  : excluded test orders, duplicate records, and any unresolved rows

Usage:
    python scripts/clean_data.py
"""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

# Project paths (resolved relative to this script: <root>/scripts/clean_data.py)
ROOT_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
REJECTED_DIR = ROOT_DIR / "data" / "rejected"

# Canonical city mapping covering all 13 raw variants (case, aliases, trailing spaces)
CITY_MAP = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}

CANONICAL_CITIES = {"Bengaluru", "Mumbai", "Gurugram", "Hyderabad"}

# Business columns that must match within any duplicate (order_id, status) group
# once city and timestamp timezone are normalized.
CANONICAL_COMPARE_COLS = [
    "order_id",
    "customer_id",
    "store_id",
    "rider_id",
    "city",
    "created_at_ist",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test",
]


def normalize_timestamps_to_ist(df: pd.DataFrame) -> pd.Series:
    """
    Convert orders.created_at to timezone-aware IST (Asia/Kolkata):
      - source_system == 'app'        -> naive local IST ('YYYY-MM-DD HH:MM:SS')
      - source_system == 'legacy_pos' -> UTC ('YYYY-MM-DDTHH:MM:SSZ') converted to IST
    """
    ts_ist = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns, Asia/Kolkata]")
    app_mask = df["source_system"] == "app"
    pos_mask = df["source_system"] == "legacy_pos"

    unknown_sources = set(df["source_system"].dropna().unique()) - {"app", "legacy_pos"}
    if unknown_sources:
        raise ValueError(f"Unexpected source_system values: {unknown_sources}")

    ts_ist.loc[app_mask] = pd.to_datetime(
        df.loc[app_mask, "created_at"], format="%Y-%m-%d %H:%M:%S"
    ).dt.tz_localize("Asia/Kolkata")

    ts_ist.loc[pos_mask] = pd.to_datetime(
        df.loc[pos_mask, "created_at"], format="%Y-%m-%dT%H:%M:%SZ", utc=True
    ).dt.tz_convert("Asia/Kolkata")

    if ts_ist.isna().any():
        raise ValueError(f"Failed to parse {int(ts_ist.isna().sum())} timestamps.")

    return ts_ist


def standardize_cities(series: pd.Series) -> pd.Series:
    """Trim whitespace, lowercase, and map to the 4 canonical city names."""
    cleaned = series.astype(str).str.strip().str.lower().map(CITY_MAP)
    if cleaned.isna().any():
        unmapped = series[cleaned.isna()].value_counts(dropna=False).to_dict()
        raise ValueError(f"Unmapped city values found: {unmapped}")
    return cleaned


def deduplicate_orders(df: pd.DataFrame, stores_city_map: dict[str, str]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Deduplicate on (order_id, status) using a deterministic canonical-record rule:
      1. Verify all normalized business columns are identical within each duplicate group.
         Any group with genuine business-value conflicts is quarantined to unresolved.
      2. For verified equivalent duplicates, rank candidates deterministically:
         - Prefer source_system == 'app' (0) over 'legacy_pos' (1)
         - Prefer raw city string that already equals canonical store city (0) over variant (1)
         - Tie-break by earliest raw_row_id
      3. Keep rank 1 as canonical; log all excluded duplicates with explicit reason.
    """
    df = df.copy()
    dup_mask = df.duplicated(subset=["order_id", "status"], keep=False)
    non_dups = df[~dup_mask].copy()
    dups = df[dup_mask].copy()

    if dups.empty:
        return df, pd.DataFrame(columns=df.columns), pd.DataFrame(columns=df.columns)

    # Step 1: Check for any genuine business conflicts after normalization
    conflict_group_keys = set()
    for key, grp in dups.groupby(["order_id", "status"], sort=False):
        if len(grp[CANONICAL_COMPARE_COLS].drop_duplicates()) > 1:
            conflict_group_keys.add(key)

    if conflict_group_keys:
        conflict_mask = dups.set_index(["order_id", "status"]).index.isin(conflict_group_keys)
        unresolved = dups[conflict_mask].copy()
        unresolved["rejection_reason"] = "conflicting_duplicate_business_values"
        dups = dups[~conflict_mask].copy()
    else:
        unresolved = pd.DataFrame(columns=list(df.columns) + ["rejection_reason"])

    # Step 2: Deterministic canonical ranking for verified-equivalent duplicates
    dups["_src_rank"] = (dups["source_system"] != "app").astype(int)
    dups["_city_rank"] = (dups["city_raw"] != dups["store_id"].map(stores_city_map)).astype(int)
    dups = dups.sort_values(["order_id", "status", "_src_rank", "_city_rank", "raw_row_id"])

    # First row in each (order_id, status) group is canonical
    is_canonical = ~dups.duplicated(subset=["order_id", "status"], keep="first")
    canonical_dups = dups[is_canonical].drop(columns=["_src_rank", "_city_rank"]).copy()
    excluded_dups = dups[~is_canonical].drop(columns=["_src_rank", "_city_rank"]).copy()

    # Map canonical raw_row_id and classify exact vs non-exact duplicate reason
    canon_lookup = canonical_dups.set_index(["order_id", "status"])
    reasons = []
    canon_row_ids = []
    for _, row in excluded_dups.iterrows():
        c_row = canon_lookup.loc[(row["order_id"], row["status"])]
        canon_row_ids.append(int(c_row["raw_row_id"]))
        diff_city = row["city_raw"] != c_row["city_raw"]
        diff_src = (row["source_system"] != c_row["source_system"]) or (
            row["created_at_raw"] != c_row["created_at_raw"]
        )
        if not diff_city and not diff_src:
            reasons.append("exact_duplicate_row")
        elif diff_city and diff_src:
            reasons.append("cross_system_and_city_variant_duplicate")
        elif diff_src:
            reasons.append("cross_system_utc_ist_duplicate")
        else:
            reasons.append("city_variant_duplicate")

    excluded_dups["canonical_raw_row_id"] = canon_row_ids
    excluded_dups["rejection_reason"] = reasons

    cleaned = pd.concat([non_dups, canonical_dups], ignore_index=True)
    cleaned = cleaned.sort_values("raw_row_id").reset_index(drop=True)
    return cleaned, excluded_dups, unresolved


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REJECTED_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load raw datasets (read-only)
    orders_raw = pd.read_csv(ROOT_DIR / "orders.csv", low_memory=False)
    customers = pd.read_csv(ROOT_DIR / "customers.csv", low_memory=False)
    stores = pd.read_csv(ROOT_DIR / "stores.csv", low_memory=False)
    riders = pd.read_csv(ROOT_DIR / "riders.csv", low_memory=False)
    exp = pd.read_csv(ROOT_DIR / "experiment_assignment.csv", low_memory=False)
    cost_hr = pd.read_csv(ROOT_DIR / "cost_rider_by_hour.csv", low_memory=False)

    raw_row_count = len(orders_raw)

    # Preserve raw lineage columns before normalization
    orders = orders_raw.copy()
    orders["raw_row_id"] = orders.index
    orders["city_raw"] = orders["city"]
    orders["created_at_raw"] = orders["created_at"]

    # 2. Exclude test orders (retain full exclusion log)
    test_mask = orders["is_test"].astype(bool)
    orders_test_excluded = orders[test_mask].copy()
    orders_test_excluded["rejection_reason"] = "is_test_true"
    orders_non_test = orders[~test_mask].copy()

    # 3. Standardize timestamps (UTC -> IST for legacy_pos; naive -> IST for app)
    orders_non_test["created_at_ist"] = normalize_timestamps_to_ist(orders_non_test)

    # 4. Standardize city names into the 4 canonical cities
    orders_non_test["city"] = standardize_cities(orders_non_test["city_raw"])

    # Verify canonical city matches stores.city for 100% of non-test rows
    stores_city_map = dict(zip(stores["store_id"], stores["city"]))
    city_mismatch = orders_non_test["city"] != orders_non_test["store_id"].map(stores_city_map)
    if city_mismatch.any():
        raise ValueError(f"Canonical city mismatch vs stores.csv on {int(city_mismatch.sum())} rows.")

    # 5. Deterministic deduplication on (order_id, status)
    orders_dedup, orders_dup_excluded, orders_unresolved = deduplicate_orders(
        orders_non_test, stores_city_map
    )

    # 6. Separate orders (DELIVERED + CANCELLED) from REFUNDED rows and link refunds
    refund_mask = orders_dedup["status"] == "REFUNDED"
    orders_clean = orders_dedup[~refund_mask].copy()
    refunds_clean = orders_dedup[refund_mask].copy()

    # Normalize refund order_id (strip '-R' suffix) to link to original DELIVERED order
    refunds_clean["refund_order_id"] = refunds_clean["order_id"]
    refunds_clean["order_id"] = refunds_clean["refund_order_id"].str.removesuffix("-R")

    delivered_lookup = orders_clean[orders_clean["status"] == "DELIVERED"].set_index("order_id")
    unlinked_refunds_mask = ~refunds_clean["order_id"].isin(delivered_lookup.index)
    if unlinked_refunds_mask.any():
        unlinked = refunds_clean[unlinked_refunds_mask].copy()
        unlinked["rejection_reason"] = "unlinked_refund_order_id"
        orders_unresolved = pd.concat([orders_unresolved, unlinked], ignore_index=True)
        refunds_clean = refunds_clean[~unlinked_refunds_mask].copy()

    # Attach original delivered order attribution separately from refund timestamp/amount
    orig_attr = delivered_lookup.loc[
        refunds_clean["order_id"],
        ["created_at_ist", "store_id", "city", "customer_id", "gmv", "discount", "delivery_fee"],
    ].reset_index(drop=True)

    refunds_out = pd.DataFrame(
        {
            "refund_order_id": refunds_clean["refund_order_id"].values,
            "order_id": refunds_clean["order_id"].values,
            "refund_created_at_ist": refunds_clean["created_at_ist"].dt.strftime("%Y-%m-%d %H:%M:%S%z").values,
            "refund_gmv": refunds_clean["gmv"].values,
            "refund_source_system": refunds_clean["source_system"].values,
            "orig_order_created_at_ist": orig_attr["created_at_ist"].dt.strftime("%Y-%m-%d %H:%M:%S%z").values,
            "orig_store_id": orig_attr["store_id"].values,
            "orig_city": orig_attr["city"].values,
            "orig_customer_id": orig_attr["customer_id"].values,
            "orig_gmv": orig_attr["gmv"].values,
            "orig_discount": orig_attr["discount"].values,
            "orig_delivery_fee": orig_attr["delivery_fee"].values,
            "raw_row_id": refunds_clean["raw_row_id"].values,
        }
    )

    # Format orders_clean columns cleanly (preserve missing values as NaN/null)
    orders_out = pd.DataFrame(
        {
            "order_id": orders_clean["order_id"],
            "customer_id": orders_clean["customer_id"],
            "store_id": orders_clean["store_id"],
            "rider_id": orders_clean["rider_id"],
            "city": orders_clean["city"],
            "created_at_ist": orders_clean["created_at_ist"].dt.strftime("%Y-%m-%d %H:%M:%S%z"),
            "source_system": orders_clean["source_system"],
            "status": orders_clean["status"],
            "gmv": orders_clean["gmv"],
            "discount": orders_clean["discount"],
            "delivery_fee": orders_clean["delivery_fee"],
            "promo_code": orders_clean["promo_code"],
            "promised_minutes": orders_clean["promised_minutes"],
            "delivered_minutes": orders_clean["delivered_minutes"],
            "raw_row_id": orders_clean["raw_row_id"],
        }
    )

    # 7. Validation & Reconciliation Checks
    assert len(orders_test_excluded) == 917, f"Expected 917 test rows, got {len(orders_test_excluded)}"
    assert (
        len(orders_test_excluded)
        + len(orders_dup_excluded)
        + len(orders_unresolved)
        + len(orders_out)
        + len(refunds_out)
        == raw_row_count
    ), "Row count reconciliation failed!"
    assert orders_out["order_id"].is_unique, "orders_cleaned.order_id is not unique!"
    assert refunds_out["refund_order_id"].is_unique, "refunds_cleaned.refund_order_id is not unique!"
    assert refunds_out["order_id"].is_unique, "refunds_cleaned.order_id is not unique!"
    assert set(orders_out["city"]).issubset(CANONICAL_CITIES), "Non-canonical city in orders_cleaned!"
    assert orders_out["customer_id"].isin(customers["customer_id"]).all(), "Orphan customer_id in orders_cleaned!"
    assert orders_out["store_id"].isin(stores["store_id"]).all(), "Orphan store_id in orders_cleaned!"
    assert orders_out["rider_id"].isin(riders["rider_id"]).all(), "Orphan rider_id in orders_cleaned!"
    assert set(orders_out["status"].unique()) == {"DELIVERED", "CANCELLED"}, "Unexpected status in orders_cleaned!"

    # 8. Write processed and rejected outputs
    orders_out.to_csv(PROCESSED_DIR / "orders_cleaned.csv", index=False)
    refunds_out.to_csv(PROCESSED_DIR / "refunds_cleaned.csv", index=False)
    customers.to_csv(PROCESSED_DIR / "customers_cleaned.csv", index=False)
    stores.to_csv(PROCESSED_DIR / "stores_cleaned.csv", index=False)
    riders.to_csv(PROCESSED_DIR / "riders_cleaned.csv", index=False)
    exp.to_csv(PROCESSED_DIR / "experiment_assignment_cleaned.csv", index=False)
    cost_hr.to_csv(PROCESSED_DIR / "cost_rider_by_hour_cleaned.csv", index=False)

    # Format created_at_ist in duplicate log for readability
    orders_dup_out = orders_dup_excluded.copy()
    orders_dup_out["created_at_ist"] = orders_dup_out["created_at_ist"].dt.strftime("%Y-%m-%d %H:%M:%S%z")
    orders_dup_out.to_csv(REJECTED_DIR / "orders_duplicates_excluded.csv", index=False)
    orders_test_excluded.to_csv(REJECTED_DIR / "orders_test_excluded.csv", index=False)
    orders_unresolved.to_csv(REJECTED_DIR / "orders_unresolved.csv", index=False)

    # Print full reconciliation summary
    summary = {
        "raw_orders_rows": int(raw_row_count),
        "excluded_test_rows": int(len(orders_test_excluded)),
        "non_test_rows": int(len(orders_non_test)),
        "excluded_duplicate_rows": int(len(orders_dup_excluded)),
        "excluded_duplicate_reasons": orders_dup_excluded["rejection_reason"].value_counts().to_dict(),
        "excluded_duplicate_by_status": orders_dup_excluded["status"].value_counts().to_dict(),
        "unresolved_rows": int(len(orders_unresolved)),
        "orders_cleaned_rows": int(len(orders_out)),
        "orders_cleaned_by_status": orders_out["status"].value_counts().to_dict(),
        "refunds_cleaned_rows": int(len(refunds_out)),
        "refunds_linked_to_delivered": int(refunds_out["order_id"].isin(delivered_lookup.index).sum()),
        "orders_cleaned_unique_order_ids": int(orders_out["order_id"].nunique()),
        "refunds_cleaned_unique_order_ids": int(refunds_out["order_id"].nunique()),
        "orders_cleaned_nulls": {k: int(v) for k, v in orders_out.isna().sum().items() if v > 0},
        "refunds_cleaned_nulls": {k: int(v) for k, v in refunds_out.isna().sum().items() if v > 0},
        "reconciliation_sum": int(
            len(orders_test_excluded)
            + len(orders_dup_excluded)
            + len(orders_unresolved)
            + len(orders_out)
            + len(refunds_out)
        ),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
