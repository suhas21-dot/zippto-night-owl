# Zippto Night Owl v1.1 — Business Questions Analysis (Q1–Q5)

**Script:** `scripts/business_questions_analysis.py`  
**Data Sources:** `data/processed/orders_cleaned.csv`, `data/processed/refunds_cleaned.csv`  
**Cross-Check:** Reconciled against `reports/04_financial_summary.csv`  
**Scope:** Questions 1–5 only (`DELIVERED` orders after cleaning; `Since launch` = `2026-09-28 00:00:00+05:30` to `2026-11-22 23:59:33+05:30`, 56 days; `Night` = `00:00–03:59 IST`).

---

## Q1
> **1. How many delivered orders are there after cleaning (all 16 weeks)?**

- **Direct Answer:** **`316,981`** delivered orders.

### Supporting Figures
| Period | Status | Cleaned Rows | Unique `order_id`s |
|---|---|---:|---:|
| All 16 Weeks (`2026-08-03` to `2026-11-22`) | `DELIVERED` | 316,981 | 316,981 |
| All 16 Weeks *(excluded from Q1)* | `CANCELLED` | 8,661 | 8,661 |

- **Business Interpretation:** After removing 917 test orders and 3,685 non-test duplicate rows (including 3,461 duplicate `DELIVERED` rows), Zippto fulfilled 316,981 unique delivered orders over the 16-week window (~2,830 orders/day).
- **Assumptions & Limitations:** Follows `questions.md` (*"delivered orders only"*); `CANCELLED` orders (`8,661`) and `REFUNDED` rows (`10,005` deduplicated adjustment rows) are excluded from the order count.

---

## Q2
> **2. What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.**

- **Direct Answer:**
  1. **Bengaluru:** `₹32,123,771.74`
  2. **Mumbai:** `₹29,164,027.49`
  3. **Gurugram:** `₹17,017,372.66`
  4. **Hyderabad:** `₹16,815,852.52`
  *(Total post-launch Net GMV across all 4 cities: **`₹95,121,024.41`**)*

### Supporting Table (Since Launch: `2026-09-28` to `2026-11-22`)
| Rank | City | Delivered Orders | Gross GMV (INR) | Linked Refunds (INR) | Net GMV (INR) | Share of Net GMV |
|---:|---|---:|---:|---:|---:|---:|
| **1** | **Bengaluru** | 58,749 | 32,768,928.70 | -645,156.96 | **32,123,771.74** | 33.77% |
| **2** | **Mumbai** | 53,326 | 29,750,190.00 | -586,162.51 | **29,164,027.49** | 30.66% |
| **3** | **Gurugram** | 31,009 | 17,351,666.92 | -334,294.26 | **17,017,372.66** | 17.89% |
| **4** | **Hyderabad** | 30,642 | 17,133,019.82 | -317,167.30 | **16,815,852.52** | 17.68% |
| — | **Total** | **173,726** | **97,003,805.44** | **-1,882,781.03** | **95,121,024.41** | **100.00%** |

- **Business Interpretation:** Bengaluru and Mumbai together generate **64.43%** of post-launch Net GMV, nearly double the combined volume of Gurugram and Hyderabad.
- **Assumptions & Limitations:** Refunds are linked 1:1 to their original `DELIVERED` order via normalized `order_id` (`removesuffix("-R")`) and attributed to the original order's timestamp and canonical city, preventing after-midnight refund processing timestamps from distorting post-launch or city totals.

---

## Q3
> **3. What share of orders since launch are night orders (%)?**

- **Direct Answer:** **`16.89%`** (`29,343` night orders out of `173,726` total delivered orders since launch).

### Supporting Table (Since Launch)
| Segment (IST) | Delivered Orders | Share (%) |
|---|---:|---:|
| **Night (`00:00–03:59 IST`)** | 29,343 | **16.89%** |
| **Day (`04:00–23:59 IST`)** | 144,383 | **83.11%** |
| **Total Since Launch** | **173,726** | **100.00%** |

- **Business Interpretation:** Within 8 weeks of launch, the 4-hour night window (`00:00–04:00 IST`) already captures ~1 in 6 delivered orders (`16.89%`), demonstrating meaningful late-night customer demand across the 16 night-enabled stores.
- **Assumptions & Limitations:** Measured on `DELIVERED` orders only using `created_at_ist >= 2026-09-28 00:00:00+05:30`. `0` orders fall on the exact `04:00:00` boundary.

---

## Q4
> **4. What is the average order value (GMV) of night orders and of day orders since launch?**

- **Direct Answer:**
  - **Night AOV (Gross GMV):** **`₹475.08`**
  - **Day AOV (Gross GMV):** **`₹575.30`**
  *(Overall since-launch AOV: `₹558.37`)*

### Supporting Table (Since Launch)
| Segment | Delivered Orders | Gross GMV (INR) | **AOV (Gross GMV, INR)** | Net GMV (INR) | Net AOV *(Context)* |
|---|---:|---:|---:|---:|---:|
| **Night** | 29,343 | 13,940,154.26 | **475.08** | 13,561,155.98 | 462.16 |
| **Day** | 144,383 | 83,063,651.18 | **575.30** | 81,559,868.43 | 564.89 |
| **All** | **173,726** | **97,003,805.44** | **558.37** | **95,121,024.41** | **547.53** |

- **Business Interpretation:** Night orders have a **₹100.22 (-17.4%) lower AOV** than day orders (`₹475.08` vs `₹575.30`), consistent with smaller late-night convenience/snack baskets compared to daytime household grocery baskets. Lower basket size directly compresses goods gross margin per order (`22%`) at night.
- **Assumptions & Limitations:** `questions.md` specifies *"average order value (GMV)"*, so Gross GMV per delivered order is reported as the primary answer; Net AOV (after linked refunds) is shown alongside for completeness.

---

## Q5
> **5. What is the on-time % (delivered within the promised minutes) for night and for day orders since launch?**

- **Direct Answer:**
  - **Night On-Time %:** **`80.31%`** (`23,566 / 29,343`)
  - **Day On-Time %:** **`66.58%`** (`96,136 / 144,383`)
  *(Overall since-launch On-Time %: `68.90%`)*

### Supporting Table (Since Launch)
| Segment | Delivered Orders | On-Time (`<= promised`) | **On-Time % (`<= promised`)** | Exact Boundary (`== promised`) | Strictly `< promised` % |
|---|---:|---:|---:|---:|---:|
| **Night** | 29,343 | 23,566 | **80.31%** | 2,539 | 71.66% |
| **Day** | 144,383 | 96,136 | **66.58%** | 15,823 | 55.62% |
| **All** | **173,726** | **119,702** | **68.90%** | **18,362** | **58.33%** |

- **Business Interpretation:** Night deliveries outperform day deliveries by **+13.73 percentage points** (`80.31%` vs `66.58%`), likely benefiting from lighter late-night traffic and dedicated night-store operations, despite higher per-order rider costs.
- **Assumptions & Limitations:** *"Within the promised minutes"* is evaluated as `delivered_minutes <= promised_minutes` (standard inclusive SLA). `delivered_minutes` has **0 nulls** across all `173,726` post-launch `DELIVERED` orders.

---

## Validation & Reconciliation Checks

| Check | Result | Status |
|---|---|---|
| Q1 `order_id` uniqueness | `316,981` unique / `316,981` rows; matches `04_financial_summary.csv` | **PASS** |
| Q2 City Net GMV sum | `₹95,121,024.41` matches overall post-launch Net GMV | **PASS** |
| Q3 Night + Day orders | `29,343 + 144,383 = 173,726` (`16.89% + 83.11% = 100.00%`) | **PASS** |
| Q4 & Q5 Cross-check | Exact match with `reports/04_financial_summary.csv` | **PASS** |
| `delivered_minutes` completeness | `0` nulls in post-launch `DELIVERED` orders | **PASS** |
