# Zippto Night Owl v1.1 — Data Cleaning & Reconciliation Report

**Pipeline Script:** `scripts/clean_data.py`  
**Execution Date:** 2026-12-25  
**Source Integrity:** All original CSV and JSON files in the project root were read-only and left completely unmodified.

---

## 1. Pipeline Architecture & Generated Artifacts

| Location | Artifact | Purpose | Row Count |
|---|---|---|---:|
| `scripts/clean_data.py` | Pipeline script | Deterministic, reproducible cleaning & validation | — |
| `data/processed/orders_cleaned.csv` | Fact (Orders) | Non-test, deduplicated `DELIVERED` & `CANCELLED` orders (IST, canonical cities) | 325,642 |
| `data/processed/refunds_cleaned.csv` | Fact (Refunds) | Deduplicated `REFUNDED` rows linked via normalized `order_id` + original order attribution | 10,005 |
| `data/processed/customers_cleaned.csv` | Dimension | Validated `customers.csv` | 42,000 |
| `data/processed/stores_cleaned.csv` | Dimension | Validated `stores.csv` | 28 |
| `data/processed/riders_cleaned.csv` | Dimension | Validated `riders.csv` | 240 |
| `data/processed/experiment_assignment_cleaned.csv` | Dimension | Validated `experiment_assignment.csv` | 42,000 |
| `data/processed/cost_rider_by_hour_cleaned.csv` | Cost lookup | Validated `cost_rider_by_hour.csv` | 24 |
| `data/rejected/orders_test_excluded.csv` | Exclusion log | All `is_test == True` rows (`C_TEST_QA`) | 917 |
| `data/rejected/orders_duplicates_excluded.csv` | Exclusion log | Excluded duplicate `(order_id, status)` rows with `rejection_reason` & `canonical_raw_row_id` | 3,685 |
| `data/rejected/orders_unresolved.csv` | Quarantine | Conflicting duplicates or unlinked refunds (empty) | 0 |

---

## 2. Cleaning Transformations & Rules

### 2.1 Test Order Exclusion
- Excluded all **917** rows where `is_test == True` (all belonging to `customer_id == 'C_TEST_QA'`; 886 `DELIVERED`, 31 `CANCELLED`).
- Retained full raw records with `rejection_reason = "is_test_true"` in `data/rejected/orders_test_excluded.csv`.
- Remaining non-test rows: **339,332**.

### 2.2 Timestamp Standardization (UTC → IST)
- `source_system == 'legacy_pos'` (102,224 raw rows): parsed as UTC (`YYYY-MM-DDTHH:MM:SSZ`) and converted to `Asia/Kolkata` (`+05:30`).
- `source_system == 'app'` (238,025 raw rows): localized directly to `Asia/Kolkata` (`YYYY-MM-DD HH:MM:SS`).
- Output stored in `created_at_ist` (`%Y-%m-%d %H:%M:%S%z`) with **0** `NaT` values.

### 2.3 City Standardization
- Trimmed whitespace, lowercased, and mapped all 13 raw variants (`Bengaluru`, `bengaluru `, `Bangalore`, `BLR`, `Mumbai`, `mumbai`, `Bombay`, `Gurugram`, `gurugram`, `Gurgaon`, `Hyderabad`, `hyderabad `, `Hyd`) to the **4 canonical cities**: `Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`.
- Validated **0** mismatches against `stores.city` across all 339,332 non-test rows.

### 2.4 Duplicate `(order_id, status)` Investigation & Canonical Rule
- **Investigation finding:** Across all 3,702 raw duplicate `(order_id, status)` pairs (including 17 within `is_test == True`), **0 groups** had any difference in business columns (`customer_id`, `store_id`, `rider_id`, canonical `city`, `created_at_ist`, `status`, `gmv`, `discount`, `delivery_fee`, `promo_code`, `promised_minutes`, `delivered_minutes`, `is_test`) after city and IST normalization.
- **Deterministic canonical-record rule:**
  1. Verify all normalized business columns match within each `(order_id, status)` group (any conflict would be quarantined to `orders_unresolved.csv`).
  2. Rank equivalent candidates deterministically by:
     - `source_system == 'app'` preferred over `'legacy_pos'`
     - Raw `city` matching `stores.city` preferred over spelling variants
     - Earliest `raw_row_id` as tie-breaker
  3. Excluded **3,685** non-test duplicate rows (logged in `data/rejected/orders_duplicates_excluded.csv`):
     - `exact_duplicate_row`: **1,127**
     - `city_variant_duplicate`: **1,015**
     - `cross_system_utc_ist_duplicate`: **774**
     - `cross_system_and_city_variant_duplicate`: **769**
     - By status: `DELIVERED` **3,461**, `REFUNDED` **123**, `CANCELLED` **101**.

### 2.5 Refund Linkage & Separate Attribution
- Raw `REFUNDED` rows (**10,128**) reduced to **10,005** unique refund records after removing **123** duplicate `(order_id, status)` rows.
- Normalized `refund_order_id` (`O0306630-R` → `O0306630` via `removesuffix("-R")`) linked **10,005 / 10,005 (100%)** of refunds to their original `DELIVERED` orders in `orders_cleaned.csv`.
- `data/processed/refunds_cleaned.csv` preserves refund timestamp (`refund_created_at_ist`) and negative amount (`refund_gmv`) separately from original order attribution (`orig_order_created_at_ist`, `orig_store_id`, `orig_city`, `orig_customer_id`, `orig_gmv`, `orig_discount`, `orig_delivery_fee`).

### 2.6 Cancelled Orders & Missing Values
- All **8,661** deduplicated `CANCELLED` orders are preserved in `data/processed/orders_cleaned.csv` with `status == 'CANCELLED'`.
- Missing values are preserved without imputation:
  - `orders_cleaned.promo_code`: **267,070** nulls (orders without a promo code).
  - `orders_cleaned.delivered_minutes`: **8,661** nulls (100% of `CANCELLED` orders; 0 nulls on `DELIVERED` orders).
  - `refunds_cleaned`: **0** nulls.

---

## 3. Reconciliation & Validation Summary

| Check | Result | Status |
|---|---|---|
| Raw `orders.csv` row count | 340,249 | Verified |
| `orders_test_excluded` + `orders_duplicates_excluded` + `orders_unresolved` + `orders_cleaned` + `refunds_cleaned` | `917 + 3,685 + 0 + 325,642 + 10,005 = 340,249` | **PASS** |
| `orders_cleaned.order_id` uniqueness | 325,642 unique / 325,642 rows | **PASS** |
| `refunds_cleaned.refund_order_id` & `order_id` uniqueness | 10,005 unique / 10,005 rows | **PASS** |
| Refund-to-Delivered linkage | 10,005 / 10,005 (100%) | **PASS** |
| Canonical city set in `orders_cleaned` | `{'Bengaluru', 'Mumbai', 'Gurugram', 'Hyderabad'}` (0 mismatches vs `stores.csv`) | **PASS** |
| Foreign keys (`customer_id`, `store_id`, `rider_id`) | 0 orphan keys in `orders_cleaned` | **PASS** |
| Status values in `orders_cleaned` | `DELIVERED` (316,981), `CANCELLED` (8,661) | **PASS** |
