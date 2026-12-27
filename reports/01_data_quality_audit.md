# Zippto Night Owl v1.1 — Data Quality Audit Report

**Audit Date:** 2026-12-25  
**Scope:** Complete read-only inspection of all 9 files in `1797833337810-zippto_night_owl_v1.1` using Python `3.12.9` and `pandas 2.3.3`. No original files were modified, no records were cleaned or deleted, and no final profitability metrics were computed.

---

## 1. File Inventory, Row & Column Counts

All 9 expected files are present in the workspace:

| File | Type | Size (Bytes) | Rows | Columns | Memory (pandas) |
|---|---|---:|---:|---:|---:|
| `orders.csv` | Fact (CSV) | 36,922,116 | 340,249 | 15 | 174.59 MB |
| `customers.csv` | Dimension (CSV) | 1,172,579 | 42,000 | 3 | 6.89 MB |
| `stores.csv` | Dimension (CSV) | 628 | 28 | 3 | < 0.01 MB |
| `riders.csv` | Dimension (CSV) | 4,094 | 240 | 2 | 0.03 MB |
| `experiment_assignment.csv` | Dimension (CSV) | 1,260,629 | 42,000 | 3 | 6.97 MB |
| `cost_rider_by_hour.csv` | Cost lookup (CSV) | 208 | 24 | 2 | < 0.01 MB |
| `cost_sheet.json` | Cost config (JSON) | 324 | 4 keys | — | — |
| `README.md` | Documentation | 810 | 11 lines | — | — |
| `questions.md` | Business spec | 1,811 | 22 lines | — | — |

---

## 2. Schema, Missing Values & Data Types

### `orders.csv` (340,249 rows × 15 columns)

| Column | pandas dtype | Null Count | Null % | Distinct (non-null) | Notes |
|---|---|---:|---:|---:|---|
| `order_id` | `object` | 0 | 0.00% | 336,547 | Contains duplicates & `-R` refund suffix |
| `customer_id` | `object` | 0 | 0.00% | 40,403 | Includes `C_TEST_QA` (917 rows) |
| `store_id` | `object` | 0 | 0.00% | 28 | Clean FK to `stores.csv` |
| `rider_id` | `object` | 0 | 0.00% | 240 | Clean FK to `riders.csv` |
| `city` | `object` | 0 | 0.00% | 13 | 13 spelling/case/whitespace variants |
| `created_at` | `object` | 0 | 0.00% | 333,070 | Mixed naive IST & UTC `Z` strings |
| `source_system` | `object` | 0 | 0.00% | 2 | `app`, `legacy_pos` |
| `status` | `object` | 0 | 0.00% | 3 | `DELIVERED`, `REFUNDED`, `CANCELLED` |
| `gmv` | `float64` | 0 | 0.00% | 105,242 | Negative for all `REFUNDED` rows |
| `discount` | `float64` | 0 | 0.00% | 5,120 | `0.0` when `promo_code` is null |
| `delivery_fee` | `float64` | 0 | 0.00% | 3 | Values: `0.0`, `15.0`, `25.0` |
| `promo_code` | `object` | 280,899 | 82.56% | 2 | `SAVE15`, `NIGHT15`, or null |
| `promised_minutes` | `int64` | 0 | 0.00% | 2 | Values: `10`, `15` |
| `delivered_minutes` | `float64` | 18,921 | 5.56% | 24 | Null for all `CANCELLED` (8,793) & `REFUNDED` (10,128) |
| `is_test` | `bool` | 0 | 0.00% | 2 | `False` (339,332), `True` (917) |

### Dimension & Cost Tables
- **`customers.csv` (42,000 × 3):** `customer_id` (`object`), `city` (`object`), `signup_date` (`object`, `2025-06-30` to `2026-08-03`). **0 nulls.**
- **`stores.csv` (28 × 3):** `store_id` (`object`), `city` (`object`), `night_enabled` (`bool`: 16 `True`, 12 `False`). **0 nulls.**
- **`riders.csv` (240 × 2):** `rider_id` (`object`), `city` (`object`). **0 nulls.**
- **`experiment_assignment.csv` (42,000 × 3):** `customer_id` (`object`), `experiment_group` (`object`: `free_delivery` 21,098; `control` 20,902), `assigned_at` (`object`: all `2026-09-28`). **0 nulls.**
- **`cost_rider_by_hour.csv` (24 × 2):** `hour` (`int64`: `0`–`23`), `rider_cost_per_order` (`float64`: `34.0`, `42.0`, `58.0`). **0 nulls.**

---

## 3. Duplicate Rows & Primary Key Integrity

| Table | Primary Key | Exact Duplicate Rows | Rows Sharing Duplicate PK | Distinct Duplicate PKs |
|---|---|---:|---:|---:|
| `orders.csv` | `order_id` | 1,133 | 7,404 | 3,702 |
| `customers.csv` | `customer_id` | 0 | 0 | 0 |
| `stores.csv` | `store_id` | 0 | 0 | 0 |
| `riders.csv` | `rider_id` | 0 | 0 | 0 |
| `experiment_assignment.csv` | `customer_id` | 0 | 0 | 0 |
| `cost_rider_by_hour.csv` | `hour` | 0 | 0 | 0 |

### Breakdown of `orders.csv` Duplicates
- **3,702** distinct `(order_id, status)` pairs appear twice (7,404 rows total; **3,702 extra rows**):
  - **1,133 exact duplicate groups** (1,133 extra identical rows: `DELIVERED` 1,053, `REFUNDED` 42, `CANCELLED` 38).
  - **2,569 non-exact duplicate groups** where `order_id` and `status` match, but other columns differ:
    - Differing in `('city',)` only: **1,022** groups (e.g., `Bengaluru` vs `Bangalore`).
    - Differing in `('created_at', 'source_system')` only: **775** groups (same order ingested from both `app` in IST and `legacy_pos` in UTC, representing the exact same instant).
    - Differing in `('city', 'created_at', 'source_system')`: **772** groups.
- **Implication:** `drop_duplicates()` on full rows removes only **1,133** rows, leaving **2,569** duplicate orders unless deduplicated on `order_id` (after timestamp/city normalization or keeping one record per `order_id`).

---

## 4. Numeric Ranges & Invalid Values

### `orders.csv` Numeric Summary
- **`gmv`**: min `-3,166.67`, median `501.25`, max `4,088.40`. Negative count: **10,128** (100% of `REFUNDED` rows; all `DELIVERED` and `CANCELLED` rows have `gmv >= 1.0`). Zero count: **0**.
- **`discount`**: min `0.00`, median `0.00`, max `75.00`. Zero count: **280,899** (100% match with `promo_code IS NULL`).
  - **171 non-refunded rows** have `discount > gmv` (e.g., `T`-prefixed test orders with `gmv = 1.0` and `discount` up to `75.00`).
- **`delivery_fee`**: min `0.00`, median `15.00`, max `25.00`. Values: `15.0` (299,102), `0.0` (26,806), `25.0` (14,341).
- **`promised_minutes`**: min `10`, max `15`. Values: `10` (307,854), `15` (32,395).
- **`delivered_minutes`**: min `4.0`, median `9.0`, max `27.0`. Nulls: **18,921** (all `CANCELLED` and `REFUNDED` rows; 0 nulls in `DELIVERED`).

---

## 5. Categorical Profiling (`orders.csv` & Dimensions)

### `status` (`orders.csv`)
| Status | Row Count | Share |
|---|---:|---:|
| `DELIVERED` | 321,328 | 94.44% |
| `REFUNDED` | 10,128 | 2.98% |
| `CANCELLED` | 8,793 | 2.58% |

### `city` (`orders.csv` — 13 raw variants vs 4 canonical cities in dimensions)
- **Bengaluru:** `'Bengaluru'` (80,300), `'bengaluru '` *(trailing space)* (11,624), `'Bangalore'` (11,578), `'BLR'` (11,501)
- **Mumbai:** `'Mumbai'` (72,839), `'Bombay'` (15,687), `'mumbai'` (15,577)
- **Gurugram:** `'Gurugram'` (42,640), `'Gurgaon'` (9,228), `'gurugram'` (9,088)
- **Hyderabad:** `'Hyderabad'` (42,111), `'hyderabad '` *(trailing space)* (9,041), `'Hyd'` (9,035)
- **102,359** order rows do not match `stores.city` on raw string comparison due to these variants.
- Dimension tables (`customers.csv`, `stores.csv`, `riders.csv`) use only the 4 canonical spellings: `Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`.

### `source_system`, `promo_code`, and `is_test` (`orders.csv`)
- **`source_system`:** `app` = **238,025** (69.96%), `legacy_pos` = **102,224** (30.04%).
- **`promo_code`:** `NaN` = **280,899** (82.56%, all `discount == 0.0`), `SAVE15` = **53,726** (15.79%, discount `13.94`–`75.00`), `NIGHT15` = **5,624** (1.65%, discount `10.95`–`75.00`).
- **`is_test`:** `False` = **339,332** (99.73%), `True` = **917** (0.27%).

---

## 6. Timestamp Formats & UTC vs. IST Identification

`created_at` in `orders.csv` has **0 nulls** and **0 unparseable rows**, split cleanly into two formats matching `source_system`:

| `source_system` | Rows | Format Pattern | Timezone | IST Range (after conversion) | 00:00–03:59 IST Share | 18:00–22:59 IST Share |
|---|---:|---|---|---|---|---|
| `app` | 238,025 | `YYYY-MM-DD HH:MM:SS` | Naive **IST** (`Asia/Kolkata`) | `2026-08-03 06:00:31` to `2026-11-23 04:33:26` | 10.00% | 36.17% |
| `legacy_pos` | 102,224 | `YYYY-MM-DDTHH:MM:SSZ` | **UTC** (`+00:00`) | `2026-08-03 06:00:34` to `2026-11-23 05:03:47` | 9.98% | 36.57% |

- **102,224 raw rows** (`legacy_pos`) are stamped in UTC (`Z` suffix). Converting `legacy_pos` from UTC to IST (`+05:30`) aligns its start/end range and hourly traffic profile (`00:00–03:59` and `18:00–22:59`) with `app`.
- `customers.signup_date` (`YYYY-MM-DD`, `2025-06-30` to `2026-08-03`) and `experiment_assignment.assigned_at` (`YYYY-MM-DD`, all `2026-09-28`) parse cleanly with 0 `NaT`.

---

## 7. Referential Integrity & Cross-Table Relationships

| Relationship | Child Non-Null | Orphan Rows | Orphan Unique Keys | Unreferenced Parent Keys |
|---|---:|---:|---:|---:|
| `orders.customer_id -> customers.customer_id` | 340,249 | **917** | **1** (`C_TEST_QA`) | 1,598 |
| `orders.store_id -> stores.store_id` | 340,249 | 0 | 0 | 0 |
| `orders.rider_id -> riders.rider_id` | 340,249 | 0 | 0 | 0 |
| `orders.customer_id -> experiment_assignment.customer_id` | 340,249 | **917** | **1** (`C_TEST_QA`) | 1,598 |
| `experiment_assignment.customer_id -> customers.customer_id` | 42,000 | 0 | 0 | 0 |

- **City Consistency:** After stripping whitespace and mapping the 13 `orders.city` variants to the 4 canonical cities, **0** rows mismatch `stores.city`, **0** mismatch `riders.city`, and **0** non-orphan rows mismatch `customers.city`.
- **Night Store Alignment:** Across all 340,249 raw rows, **1,267** rows have timestamps in `00:00–03:59 IST` at stores with `night_enabled = False` (640 post-launch). **100% (1,267 / 1,267)** of those are `REFUNDED` rows (refunds processed at night for daytime orders), and **0** `DELIVERED` or `CANCELLED` night orders occur at non-night-enabled stores.

---

## 8. Refund, Cancellation & Test-Order Patterns

- **Refunds (`status == 'REFUNDED'`, 10,128 rows):**
  - Every `REFUNDED` row has `gmv < 0` (`-3,166.67` to `-24.55`), `discount = 0.0`, `delivery_fee = 0.0`, `promo_code = NaN`, `delivered_minutes = NaN`, and `is_test = False`.
  - **Key linkage quirk:** `REFUNDED` `order_id` values have **`-R` appended** (length 10, e.g., `O0306630-R`), whereas `DELIVERED` `order_id` values have length 8 (e.g., `O0306630`). Exact string join yields **0** matches; stripping the `-R` suffix links **10,128 / 10,128 (100%)** of refund rows to `DELIVERED` orders.
- **Cancellations (`status == 'CANCELLED'`, 8,793 rows):**
  - Have positive `gmv` (`1.0` to `3,243.64`), `rider_id` populated (240 riders), `delivered_minutes = NaN`, and include 31 `is_test = True` rows.
- **Test Orders (`is_test == True`, 917 rows):**
  - **100% (917 / 917)** belong to `customer_id == 'C_TEST_QA'`, which is the sole orphan `customer_id` missing from `customers.csv` and `experiment_assignment.csv`.
  - Breakdown by status: `DELIVERED` = **886**, `CANCELLED` = **31**, `REFUNDED` = **0**.
  - Includes `T`-prefixed `order_id`s with `gmv = 1.0` where `discount > gmv`.

---

## 9. Cost Files Completeness

- **`cost_rider_by_hour.csv`:** Complete for all **24 hours (`0`–`23`)** with 0 missing hours and 0 nulls:
  - Hours `0–3` (Night): `58.0` INR/order
  - Hours `4–5` and `22–23` (Shoulder): `42.0` INR/order
  - Hours `6–21` (Day): `34.0` INR/order
- **`cost_sheet.json`:** Contains all required fixed/percentage parameters:
  - `gross_margin_on_goods`: `0.22` (22% of `GMV - discount`)
  - `packaging_cost_per_order`: `7.0` INR/order
  - `night_store_cost_per_store_per_night_inr`: `2300.0` INR per night-enabled store per night (16 night-enabled stores in `stores.csv`).

---

## 10. Top 10 Data Quality Findings & Recommended Next Steps

### Top 10 Findings
1. **Duplicate `order_id`s go beyond exact row duplicates:** There are **3,702** extra duplicate `(order_id, status)` rows—only **1,133** are exact row duplicates, while **2,569** differ in `city`, `source_system`, and/or `created_at` (cross-system ingestion from `app` and `legacy_pos`).
2. **Mixed timezones in `created_at`:** **102,224** `legacy_pos` rows are in UTC (`YYYY-MM-DDTHH:MM:SSZ`), while **238,025** `app` rows are naive IST (`YYYY-MM-DD HH:MM:SS`).
3. **Refund `order_id`s carry a `-R` suffix:** All **10,128** `REFUNDED` rows use `<order_id>-R` (e.g., `O0306630-R`), so a naive join on `order_id` fails to link any refunds to their `DELIVERED` orders.
4. **13 city variants including trailing whitespace:** **102,359** rows in `orders.csv` use non-canonical city strings (`Bombay`, `Bangalore`, `BLR`, `Gurgaon`, `Hyd`, lowercase, and `'bengaluru '` / `'hyderabad '` with trailing spaces).
5. **Test orders (`is_test = True`) are 917 rows on `C_TEST_QA`:** All 917 test rows map to `C_TEST_QA`, causing 100% of the orphan `customer_id`s against `customers.csv` and `experiment_assignment.csv`, plus `gmv = 1.0` with `discount > gmv`.
6. **Non-delivered rows must be excluded from order metrics:** `CANCELLED` (8,793) and `REFUNDED` (10,128) account for all 18,921 null `delivered_minutes` rows; `CANCELLED` rows still carry positive `gmv` and `rider_id`.
7. **Night-hour `REFUNDED` rows appear on non-night stores:** All **1,267** night-hour (`00:00–03:59 IST`) rows on `night_enabled = False` stores are `REFUNDED` rows (refunds processed at night for daytime orders), not actual night deliveries.
8. **1,598 assigned customers have zero orders:** Out of 42,000 customers in `customers.csv` and `experiment_assignment.csv`, 40,402 real customers placed orders (plus `C_TEST_QA`), so experiment denominators must use all 42,000 assigned users.
9. **Cost tables are complete:** `cost_rider_by_hour.csv` covers all 24 hours (`0–23`) and `cost_sheet.json` provides all required margin, packaging, and night-store fixed cost parameters.
10. **Dimension tables are clean:** `customers.csv`, `stores.csv`, `riders.csv`, and `experiment_assignment.csv` have 0 nulls, 0 duplicate keys, and canonical city names.

### Recommended Next Steps
1. **Build a deterministic cleaning pipeline** (producing cleaned parquet/CSV outputs without altering raw files) in this order:
   - Filter out `is_test == True` (`917` rows).
   - Parse `created_at` to `Asia/Kolkata` (`IST`) conditioned on `source_system` (`app` = localize IST; `legacy_pos` = parse UTC then convert to IST).
   - Trim whitespace and map `orders.city` to the 4 canonical cities (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`), verifying 100% match with `stores.city`.
   - Deduplicate on `(order_id, status)` (removing all 3,702 duplicate rows—1,133 exact + 2,569 cross-system/spelling duplicates).
2. **Separate `DELIVERED` orders and `REFUNDED` rows** (`base_order_id = order_id.str.removesuffix("-R")`) so refund GMV links cleanly to the original `DELIVERED` order's timestamp, store, and city.
3. **Validate cleaned counts and store-night calendar** (all 16 `night_enabled=True` stores × all nights since `2026-09-28 00:00 IST`) before computing the 12 business questions in `questions.md`.
