# Zippto Night Owl v1.1 — Business Questions Analysis (Q10–Q12)

**Reused Sources:** `reports/01_data_quality_audit.md`, `reports/02_cleaning_report.md`, `data/rejected/orders_duplicates_excluded.csv`, `data/rejected/orders_test_excluded.csv`, `data/processed/orders_cleaned.csv`, `data/processed/experiment_assignment_cleaned.csv`  
**Scope:** Questions 10–12 only (Q10–Q11 audit raw `orders.csv` ingestion; Q12 evaluates the night free-delivery experiment on `DELIVERED` orders since launch: `2026-09-28 00:00:00+05:30` to `2026-11-22 23:59:33+05:30`).

---

## Q10
> **10. How many duplicate order rows did you remove?**

- **Direct Answer:**
  - **`3,685`** non-test duplicate `(order_id, status)` rows were removed during deduplication (logged in `data/rejected/orders_duplicates_excluded.csv`).
  - Including the **`17`** duplicate `(order_id, status)` rows that occurred inside the `917` excluded `is_test == True` rows, there are **`3,702`** total raw duplicate `(order_id, status)` rows in `orders.csv`.

### Methodology & Duplicate Breakdown
1. **Test exclusion first:** `917` `is_test == True` rows (`C_TEST_QA`) were excluded to `data/rejected/orders_test_excluded.csv` (17 of these were duplicates).
2. **Normalization before deduplication:** Remaining `339,332` non-test rows were standardized to IST (`Asia/Kolkata`) and the 4 canonical cities. All `3,685` duplicate `(order_id, status)` groups had **0 business-value conflicts** after normalization.
3. **Deterministic canonical rule:** Retained `app` over `legacy_pos`, canonical `city` over variant spellings, and earliest `raw_row_id` as tie-breaker.

| Duplicate Category (Non-Test) | Removed Rows | Share |
|---|---:|---:|
| `exact_duplicate_row` | 1,127 | 30.58% |
| `city_variant_duplicate` | 1,015 | 27.54% |
| `cross_system_utc_ist_duplicate` | 774 | 21.00% |
| `cross_system_and_city_variant_duplicate` | 769 | 20.87% |
| **Total Non-Test Duplicates Removed** | **3,685** | **100.00%** |
| *(By status: `DELIVERED` 3,461; `REFUNDED` 123; `CANCELLED` 101)* | | |

- **Business Interpretation:** Only `30.58%` (`1,127`) of non-test duplicates were exact row copies; the remaining `69.42%` (`2,558`) were cross-system (`app` vs `legacy_pos`) or city-spelling duplicates that would survive a naive `drop_duplicates()` and inflate GMV/order counts if not normalized first.
- **Limitations / Ambiguities:** Depending on whether `is_test == True` rows are excluded before or after deduplication, the reported duplicate count is `3,685` (post-test exclusion) vs `3,702` (raw `orders.csv`). Both are documented transparently.

---

## Q11
> **11. How many raw rows have timestamps stamped in UTC?**

- **Direct Answer:** **`102,224`** raw rows in `orders.csv` (`30.04%` of `340,249` raw rows).

### Methodology & Breakdown
- Inspected raw `orders.csv` `created_at` string formats and `source_system` without modifying original files:

| `source_system` | Raw Rows | Share | Raw `created_at` Format | Timezone |
|---|---:|---:|---|---|
| `legacy_pos` | **102,224** | 30.04% | `YYYY-MM-DDTHH:MM:SSZ` | **UTC (`+00:00`)** |
| `app` | 238,025 | 69.96% | `YYYY-MM-DD HH:MM:SS` | Naive **IST (`+05:30`)** |
| **Total Raw `orders.csv`** | **340,249** | **100.00%** | | |

- **Business Interpretation:** Nearly one-third (`30.04%`) of raw order records originate from `legacy_pos` in UTC. Failing to convert `legacy_pos` timestamps to IST (`+05:30`) shifts evening peak orders (`18:30–22:30 IST`) into afternoon UTC hours and shifts late-evening orders (`00:00–03:59 UTC` = `05:30–09:29 IST`) into the night window, severely distorting Night vs. Day metrics.
- **Limitations:** None; 100% of `legacy_pos` rows carry the `Z` suffix and 0 `app` rows carry it.

---

## Q12
> **12. Experiment: how many night orders per assigned user did the free-delivery group and the control group place since launch, and what is the % lift?**

- **Direct Answer:**
  - **`free_delivery` group:** **`0.7467`** (`0.75`) night orders per assigned user (`15,754` orders / `21,098` assigned users)
  - **`control` group:** **`0.6501`** (`0.65`) night orders per assigned user (`13,589` orders / `20,902` assigned users)
  - **% Lift:** **`+14.85%`**

### Methodology & Supporting Table (Since Launch: `2026-09-28` to `2026-11-22`)
- Left-joined `DELIVERED` night orders (`00:00–03:59 IST`, `>= 2026-09-28 00:00 IST`) onto all `42,000` assigned customers in `experiment_assignment_cleaned.csv` (including zero-order users as `0`).

| Experiment Group | Assigned Users | Night Buyers (`1+`) | Buyer Conv. (%) | Delivered Night Orders | **Night Orders / Assigned User** | Day Orders / User *(Context)* |
|---|---:|---:|---:|---:|---:|---:|
| **`free_delivery`** | 21,098 | 4,542 | 21.53% | 15,754 | **0.7467** | 3.4539 |
| **`control`** | 20,902 | 4,426 | 21.18% | 13,589 | **0.6501** | 3.4213 |
| **Total / Lift** | **42,000** | **8,968** | **+0.35 pp** | **29,343** | **+14.85% lift** | **+0.95% (not significant; 95% CI: -0.77% to +2.67%)** |

- **Business Interpretation:**
  - Free night delivery generated a **`+14.85%` lift** in night orders per assigned user. The observed daytime difference was approximately **`+0.95%`** (`3.4539` vs `3.4213` day orders/user), with a 95% confidence interval of approximately **`-0.77%` to `+2.67%`**. This result was not statistically significant, so the experiment does not establish that daytime cannibalization is exactly zero; the interval rules out a daytime decline larger than approximately `0.77%` under the reported confidence interval.
  - Notice that buyer penetration barely moved (`21.53%` vs `21.18%`, `+0.35 pp`), meaning most of the `+14.85%` lift came from **higher order frequency among night buyers**, rather than converting new users to try night delivery.
  - **Financial implication (connecting to Q6):** Because night orders earn positive **Variable Contribution** (`+₹48.71/order` overall in Scenario A, before store fixed costs) but waive delivery fee income (`₹15`–`₹25`), any expansion of free delivery must be evaluated against the `47.2 orders/store-night` fixed-cost break-even threshold and the `-₹21.52/order` **Operating / Net Contribution**.

---

## Reconciliation & Validation Checks

| Check | Result | Status |
|---|---|---|
| Q10 Raw `orders.csv` row reconciliation | `917 + 3,685 + 0 + 325,642 + 10,005 = 340,249` | **PASS** |
| Q11 UTC + IST raw row sum | `102,224 (legacy_pos) + 238,025 (app) = 340,249` | **PASS** |
| Q12 Assigned user denominator | `21,098 + 20,902 = 42,000` (0 orphan `customer_id`s) | **PASS** |
| Q12 Night order reconciliation | `15,754 + 13,589 = 29,343` (matches Q3/Q6 total) | **PASS** |
