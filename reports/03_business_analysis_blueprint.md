# Zippto Night Owl v1.1 — Business Analysis Blueprint

**Scope:** Analytical specification for answering all 12 business questions in `questions.md` using the cleaned datasets in `data/processed/`, exclusion logs in `data/rejected/`, and cost rules in `cost_sheet.json` and `cost_rider_by_hour_cleaned.csv`.  
**Status:** Blueprint only — no final metrics or profitability results are computed here.

---

## 1. Core Definitions, Filters & Data Treatment

### 1.1 Night vs. Day Classification (IST)
- **Source column:** `orders_cleaned.created_at_ist` (already converted from UTC for `legacy_pos` and localized to `Asia/Kolkata` for `app`).
- **Definition from `questions.md`:**
  - **Night:** `00:00 <= hour(created_at_ist) < 04:00` (hours `0, 1, 2, 3` IST).
  - **Day:** All other hours (`04:00 <= hour(created_at_ist) < 24:00`, hours `4–23` IST).
- **Boundary note:** `questions.md` states *"between 00:00 and 04:00 IST"*. Standard half-open interval `[00:00, 04:00)` aligns with `cost_rider_by_hour_cleaned.csv` (`hour 0–3` = `58.0` INR vs `hour 4` = `42.0` INR). Any exact `04:00:00` timestamps should be checked during execution.

### 1.2 Since-Launch Filter
- **Definition from `questions.md`:** `created_at_ist >= '2026-09-28 00:00:00+05:30'` (Week 9 onward; coincides with `experiment_assignment_cleaned.assigned_at = 2026-09-28`).
- **Scope:** Question 1 spans all 16 weeks; Questions 2–9 and 12 use the **since-launch** window; Questions 10–11 audit the **raw** ingestion pipeline.

### 1.3 Test Orders, Cancellations & Refunds Treatment
- **Test orders (`is_test == True`, 917 rows):** Excluded from all cleaned datasets (`orders_cleaned.csv`, `refunds_cleaned.csv`) and logged in `data/rejected/orders_test_excluded.csv`.
- **Cancelled orders (`status == 'CANCELLED'`, 8,661 rows):** Retained in `orders_cleaned.csv` for auditability, but **excluded** from Questions 1–9 and 12 per `questions.md` (*"delivered orders only"*).
- **Refunds (`refunds_cleaned.csv`, 10,005 deduplicated rows):**
  - Linked 1:1 to `DELIVERED` orders via normalized `order_id` (`removesuffix("-R")`).
  - `refund_gmv` is negative (`< 0`).
  - **Attribution rule:** Refunds carry both `refund_created_at_ist` and `orig_order_created_at_ist` / `orig_city` / `orig_store_id`. Using `orig_*` attributes ensures refunds reduce the GMV of the city, time-of-day, and post-launch cohort where the order actually occurred (critical because 1,267 refund rows have `refund_created_at_ist` at `00:00–03:59 IST` on `night_enabled = False` stores).

---

## 2. Question-by-Question Analytical Specification

| # | Original Question (`questions.md`) | Exact Business Metric | Required Datasets & Columns | Formula & Filters | Validation Checks |
|---|---|---|---|---|---|
| **1** | How many **delivered orders** are there after cleaning (all 16 weeks)? | Count of cleaned delivered orders | `orders_cleaned.csv`: `order_id`, `status` | `COUNT(DISTINCT order_id)` where `status == 'DELIVERED'` (all 16 weeks) | Verify `order_id` uniqueness; `COUNT == 316,981` matching cleaning report |
| **2** | What is the **net GMV** (GMV minus refunds) by city since launch? Rank the cities. | Net GMV per canonical city, ranked descending | `orders_cleaned.csv`: `order_id`, `city`, `status`, `created_at_ist`, `gmv`; `refunds_cleaned.csv`: `order_id`, `refund_gmv`, `orig_city`, `orig_order_created_at_ist` | Filter `DELIVERED` & `created_at_ist >= 2026-09-28 00:00 IST`. `Net GMV = SUM(gmv) + SUM(refund_gmv)` (since `refund_gmv < 0`) grouped by `city` | Sum of city Net GMVs equals total post-launch Net GMV; confirm 4 canonical cities |
| **3** | What **share of orders** since launch are night orders (%)? | Night order share (%) of delivered orders | `orders_cleaned.csv`: `order_id`, `status`, `created_at_ist` | Filter `DELIVERED` & `since_launch`. `100 * COUNT(night) / COUNT(total)` | `night_count + day_count == total_post_launch_delivered`; % in `(0, 100)` |
| **4** | What is the **average order value** (GMV) of night orders and of day orders since launch? | Mean gross GMV per delivered order (Night vs. Day) | `orders_cleaned.csv`: `status`, `created_at_ist`, `gmv` | Filter `DELIVERED` & `since_launch`. `AVG(gmv)` grouped by `segment` (`Night` vs `Day`) | Check `gmv > 0` for all delivered rows; compare weighted avg to overall AOV |
| **5** | What is the **on-time %** (delivered within the promised minutes) for night and for day orders since launch? | On-time delivery rate (%) (Night vs. Day) | `orders_cleaned.csv`: `status`, `created_at_ist`, `delivered_minutes`, `promised_minutes` | Filter `DELIVERED` & `since_launch`. `100 * AVG(delivered_minutes <= promised_minutes)` by `segment` | Verify 0 nulls in `delivered_minutes` & `promised_minutes` for `DELIVERED` |
| **6** | What is the **contribution margin per order** for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)? | Contribution Margin (INR) per delivered order (Night vs. Day) | `orders_cleaned.csv`, `stores_cleaned.csv` (`night_enabled`), `cost_sheet.json`, `cost_rider_by_hour_cleaned.csv` (`hour`, `rider_cost_per_order`) | Filter `DELIVERED` & `since_launch`. Per order: `Net_Rev = 0.22 * (gmv - discount) + delivery_fee`; `Var_Cost = rider_cost(hour) + 7.0`. `Night_Store_Cost_Total = 16 * N_nights * 2300.0` (0 for Day). `CM_per_order = (SUM(Net_Rev - Var_Cost) - Night_Store_Cost_Total) / COUNT(orders)` | Verify all `hour` values `0–23` join to `cost_rider_by_hour_cleaned`; verify exact `N_nights` calendar count; reconcile store-nights with 0 orders |
| **7** | Which **city** has the most negative contribution margin per night order? | Night CM per order by city (`MIN` / most negative) | `orders_cleaned.csv`, `stores_cleaned.csv`, `cost_sheet.json`, `cost_rider_by_hour_cleaned.csv` | Filter `DELIVERED`, `since_launch`, `Night`. Same CM formula per city, using `night_enabled_stores_in_city * N_nights * 2300.0` | Verify `SUM(night_enabled_stores_by_city) == 16`; check city-level CM sum equals total Night CM |
| **8** | What is the **night repeat rate**: of customers with at least one night order since launch, what % placed 2 or more? | Repeat customer rate (%) among night buyers | `orders_cleaned.csv`: `customer_id`, `status`, `created_at_ist` | Filter `DELIVERED`, `since_launch`, `Night`. Group by `customer_id` (`n_orders`). `100 * COUNT(n_orders >= 2) / COUNT(n_orders >= 1)` | Verify `COUNT(n >= 1) > 0`; `COUNT(n >= 2) <= COUNT(n >= 1)` |
| **9** | What is the **refund rate** (refunded GMV as % of GMV) for night and for day orders since launch? | Refunded GMV % of gross GMV (Night vs. Day) | `orders_cleaned.csv`, `refunds_cleaned.csv` | Filter `DELIVERED` & `since_launch`. `100 * SUM(ABS(refund_gmv)) / SUM(gmv)` grouped by `orig_order_created_at_ist` segment (`Night` vs `Day`) | Verify 100% of `refunds_cleaned` link to `DELIVERED` orders; check `0 <= rate <= 100` |
| **10** | How many **duplicate order rows** did you remove? | Count of removed duplicate rows | `data/rejected/orders_duplicates_excluded.csv`, `data/rejected/orders_test_excluded.csv` | Report non-test duplicates removed (`3,685`) and note total raw `(order_id, status)` duplicates (`3,702` incl. `17` in test orders) | Reconcile `917 + 3,685 + 325,642 + 10,005 == 340,249` |
| **11** | How many **raw rows** have timestamps stamped in UTC? | Count of raw rows in UTC | `orders.csv`: `source_system`, `created_at` | `COUNT(*)` where `source_system == 'legacy_pos'` (all have `Z` suffix) | Verify `COUNT == 102,224` and 0 `app` rows have `Z` |
| **12** | Experiment: how many **night orders per assigned user** did the free-delivery group and the control group place since launch, and what is the % lift? | Night delivered orders per assigned user (`free_delivery` vs `control`) & % lift | `experiment_assignment_cleaned.csv` (`customer_id`, `experiment_group`), `orders_cleaned.csv` | Filter `DELIVERED`, `since_launch`, `Night`. Left-join orders onto all `42,000` assigned users. `Rate_g = SUM(night_orders_g) / COUNT(assigned_users_g)`. `Lift % = 100 * (Rate_free - Rate_ctrl) / Rate_ctrl` | Denominator must be all `21,098` (`free_delivery`) and `20,902` (`control`) users, including `1,598` zero-order users |

---

## 3. Flagged Ambiguities to Resolve or Document Explicitly

1. **Q2 & Q9 Refund Timestamp/Segment Attribution:** `refunds_cleaned.csv` has both `refund_created_at_ist` and `orig_order_created_at_ist`. Attributing by `orig_order_created_at_ist` prevents daytime-store refunds processed after midnight from distorting Night GMV and Night refund rate.
2. **Q6 & Q7 Treatment of Refunds in Contribution Margin:** `cost_sheet.json` defines `Net revenue = 22% of (GMV - discount) + delivery fee`. It does not specify whether `refund_gmv` reduces `GMV` in Q6/Q7 (i.e., `22%` margin loss or full refund deduction) or whether Q6/Q7 use gross `DELIVERED` GMV. Both should be documented or checked cleanly before finalizing.
3. **Q6 & Q7 Calendar Span (`N_nights`):** `since_launch` starts `2026-09-28 00:00 IST`. Because the dataset ends on `2026-11-23 05:03 IST` (with the last night window `00:00–04:00 IST` on `2026-11-23`), the exact inclusive count of nights (`56` vs `57` nights) must be verified from the date calendar.
4. **Q10 Duplicate Scope:** Raw data contains `3,702` duplicate `(order_id, status)` rows, of which `17` are inside `is_test == True` and `3,685` are in non-test rows (`1,127` exact + `2,558` cross-system/city-variant). Both numbers should be stated clearly.
5. **Q5 Boundary (`<=` vs `<`):** *"Within the promised minutes"* is standardly `delivered_minutes <= promised_minutes`; exact equality count (`== promised_minutes`) should be noted.

---

## 4. High-Value Additional Insights Supported by the Data

1. **Store-Level Night Utilization & Breakeven Volume:** Compare orders per store-night across all 16 `night_enabled` stores to identify underutilized stores driving the ₹2,300/night fixed cost drag.
2. **Promo Code & Discount Impact (`NIGHT15` vs `SAVE15`):** Evaluate AOV, discount cost, and repeat rate across `NIGHT15`, `SAVE15`, and no-promo orders.
3. **Hourly Rider Cost & SLA Trade-off (`00:00–03:59` vs `04:00–05:59` vs `06:00–23:59`):** Profile delivery time, on-time %, and ₹58 vs ₹42 vs ₹34 rider cost across hours to pinpoint operational bottlenecks.
4. **Experiment Cannibalization Check:** Test whether `free_delivery` users increased *total* orders or shifted daytime orders into night hours (`00:00–04:00 IST`).
5. **City-Level Refund & Cancellation Drivers:** Break down cancellation rates (`8,661` orders) and refund rates by city, store, and `source_system` (`app` vs `legacy_pos`).
