# Zippto Night Owl v1.1 — Core Financial Analysis Report

**Engine:** `scripts/analytics_engine.py`  
**Structured Output:** `reports/04_financial_summary.csv`  
**Execution Date:** 2026-12-25  
**Scope:** Full 16-week period (`2026-08-03` to `2026-11-22`) and Since-Launch (`2026-09-28 00:00 IST` to `2026-11-22 23:59 IST`, **56 calendar days/nights**).

---

## 1. Status Separation & Refund Attribution

| Period | Status | Rows | Gross GMV (INR) | Notes |
|---|---|---:|---:|---|
| All 16 Weeks | `DELIVERED` | 316,981 | 179,631,206.20 | Included in revenue, cost, and CM calculations |
| All 16 Weeks | `CANCELLED` | 8,661 | 4,844,611.57 | Excluded from revenue/cost; `delivered_minutes` preserved as null |
| All 16 Weeks | `REFUNDED` *(linked)* | 10,005 | -3,374,553.45 | Linked 1:1 to `DELIVERED` orders via normalized `order_id` |
| Since Launch | `DELIVERED` | 173,726 | 97,003,805.44 | 29,343 Night + 144,383 Day |
| Since Launch | `CANCELLED` | 4,937 | 2,687,047.47 | Excluded from revenue/cost |
| Since Launch | `REFUNDED` *(linked)* | 5,677 | -1,882,781.03 | 1,357 Night (-378,998.28) + 4,320 Day (-1,503,782.75) |

---

## 2. Cost Rules & Alternative Refund Scenarios

Per `cost_sheet.json` and `cost_rider_by_hour_cleaned.csv`:
- **Gross Margin on Goods:** `0.22 × (GMV - discount)`
- **Delivery Fee Income:** `delivery_fee`
- **Rider Cost:** Actual IST hour (`0–3`: ₹58; `4–5, 22–23`: ₹42; `6–21`: ₹34)
- **Packaging Cost:** ₹7.00 per delivered order
- **Night Store Fixed Cost:** `16 night-enabled stores × 56 calendar nights × ₹2,300 = ₹2,060,800.00` (₹128,800 per night-enabled store; ₹515,200 per city). Store-night grid = `896` store-nights (`0` store-nights had zero orders).

Because `cost_sheet.json` does not explicitly specify whether `refund_gmv` reduces contribution margin, **three scenarios** are reported separately, with a clear distinction between **Variable Contribution** (profit after variable costs, before store-night fixed costs) and **Operating / Net Contribution** (Variable Contribution minus night-store fixed costs):
- **Scenario A (Gross Delivered — literal `cost_sheet.json`):** `Variable Contribution = 0.22 × (GMV - discount) + delivery_fee - rider_cost - packaging`; `Operating / Net Contribution = Variable Contribution - night_store_fixed_cost`
- **Scenario B (Margin-Adjusted):** `0.22 × (GMV + refund_gmv - discount) + delivery_fee - rider_cost - packaging - night_store_fixed_cost` *(deducts 22% margin lost on refunded goods)*
- **Scenario C (Full-Refund Deduction):** Scenario A minus `100%` of `ABS(refund_gmv)`

---

## 3. Overall Financial Performance: Full 16 Weeks vs. Since Launch

| Metric | All 16 Weeks (All) | Since Launch (All) | Since Launch (Night: 00–04 IST) | Since Launch (Day: 04–24 IST) |
|---|---:|---:|---:|---:|
| **Delivered Orders** | 316,981 | 173,726 | 29,343 | 144,383 |
| **Refunded Orders** | 10,005 | 5,677 | 1,357 | 4,320 |
| **Gross GMV (INR)** | 179,631,206.20 | 97,003,805.44 | 13,940,154.26 | 83,063,651.18 |
| **Refund GMV (INR)** | -3,374,553.45 | -1,882,781.03 | -378,998.28 | -1,503,782.75 |
| **Net GMV (INR)** | 176,256,652.75 | 95,121,024.41 | 13,561,155.98 | 81,559,868.43 |
| **Discounts (INR)** | 3,707,360.81 | 2,011,185.76 | 318,078.94 | 1,693,106.82 |
| **Gross Margin on Goods (22%)** | 38,703,245.99 | 20,898,376.33 | 2,996,856.57 | 17,901,519.76 |
| **Delivery Fee Income (INR)** | 4,654,295.00 | 2,505,470.00 | 339,725.00 | 2,165,745.00 |
| **Net Revenue (Gross, INR)** | 43,357,540.99 | 23,403,846.33 | 3,336,581.57 | 20,067,264.76 |
| **Rider Cost (INR)** | 11,714,970.00 | 6,728,164.00 | 1,701,894.00 | 5,026,270.00 |
| **Packaging Cost (INR)** | 2,218,867.00 | 1,216,082.00 | 205,401.00 | 1,010,681.00 |
| **Variable Contribution (Pre-Fixed, Scen A)** | **29,423,703.99** | **15,459,600.33** | **+1,429,286.57** | **14,030,313.76** |
| **Variable Contribution / Order (Scen A)** | **92.82** | **88.99** | **+48.71** | **97.17** |
| **Night Store Fixed Cost (INR)** | 2,060,800.00 | 2,060,800.00 | 2,060,800.00 | 0.00 |
| **Operating / Net CM — Scenario A (INR)** | **27,362,903.99** | **13,398,800.33** | **-631,513.43** | **14,030,313.76** |
| **Operating / Net CM / Order — Scen A (INR)** | **86.32** | **77.13** | **-21.52** | **97.17** |
| **Operating / Net CM / Order — Scen B (INR)** | **83.98** | **74.74** | **-24.36** | **94.88** |
| **Operating / Net CM / Order — Scen C (INR)** | **75.68** | **66.29** | **-34.44** | **86.76** |
| **AOV (Gross GMV, INR)** | 566.69 | 558.37 | 475.08 | 575.30 |
| **On-Time % (`<= promised`)** | 67.82% | 68.90% | 80.31% | 66.58% |
| **Refund Rate (% of Gross GMV)** | 1.88% | 1.94% | 2.72% | 1.81% |

---

## 4. City-Wise Profitability (Since Launch)

### 4.1 All Orders Since Launch (Night + Day)
| City | Delivered Orders | Net GMV (INR) | Net Revenue (INR) | Variable Cost (INR) | Night Fixed Cost (INR) | Operating / Net Contribution (Scenario A, Post-Fixed Costs) (INR) | CM/Order Scen A | CM/Order Scen B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Bengaluru** | 58,749 | 32,123,771.74 | 7,908,524.64 | 2,690,045.00 | 515,200.00 | 4,703,279.64 | ₹80.06 | ₹77.64 |
| **Mumbai** | 53,326 | 29,164,027.49 | 7,177,319.68 | 2,437,974.00 | 515,200.00 | 4,224,145.68 | ₹79.21 | ₹76.80 |
| **Gurugram** | 31,009 | 17,017,372.66 | 4,183,615.17 | 1,417,993.00 | 515,200.00 | 2,250,422.17 | ₹72.57 | ₹70.20 |
| **Hyderabad** | 30,642 | 16,815,852.52 | 4,134,386.83 | 1,398,234.00 | 515,200.00 | 2,220,952.83 | ₹72.48 | ₹70.20 |

### 4.2 Night Segment Only (00:00–04:00 IST Since Launch)
| City | Night Orders | Net GMV (INR) | Net Revenue (INR) | Variable Cost (INR) | Night Fixed Cost (INR) | Operating / Net Contribution (Scenario A, Post-Fixed Costs) (INR) | CM/Order Scen A | CM/Order Scen B | CM/Order Scen C |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Bengaluru** | 10,070 | 4,672,821.09 | 1,151,934.28 | 654,550.00 | 515,200.00 | -17,815.72 | **-₹1.77** | -₹4.69 | -₹15.06 |
| **Mumbai** | 8,973 | 4,124,152.04 | 1,014,023.42 | 583,245.00 | 515,200.00 | -84,421.58 | **-₹9.41** | -₹12.34 | -₹22.73 |
| **Gurugram** | 5,239 | 2,402,155.15 | 590,355.05 | 340,535.00 | 515,200.00 | -265,379.95 | **-₹50.65** | -₹53.49 | -₹63.53 |
| **Hyderabad** | 5,061 | 2,362,027.70 | 580,268.83 | 328,965.00 | 515,200.00 | -263,896.17 | **-₹52.14** | -₹54.67 | -₹63.64 |

- **Hyderabad** has the most negative contribution margin per night order across all three scenarios (**-₹52.14** in Scenario A, **-₹54.67** in Scenario B, **-₹63.64** in Scenario C).

---

## 5. Store-Wise Profitability Highlights (Since Launch)

Full 28-store results (All / Night / Day) are stored in `reports/04_financial_summary.csv`.
- **Night-Enabled Stores (16 stores, ₹128,800 fixed cost each):**
  - **15 of 16** stores are contribution-negative at night under Scenario A (and **16 of 16** under Scenarios B and C).
  - **Best Night Store:** `SBEN01` (2,588 night orders; CM Scen A = **+₹636.62** or **+₹0.25/order**; Scen B = **-₹2.61/order**).
  - **Worst Night Stores (CM/order Scen A):** `SHYD02` (1,240 orders, **-₹54.05/order**), `SHYD00` (1,260 orders, **-₹53.82/order**), `SGUR00` (1,269 orders, **-₹53.13/order**), `SHYD01` (1,263 orders, **-₹52.31/order**).
  - **Structural Driver:** Every night order generates positive **Variable Contribution** (**+₹48.71/order** overall under Scenario A, or +₹1,429,286.57 total), while **Operating / Net Contribution** after `₹20,60,800` (`₹2,060,800.00`) in night-store fixed costs is **-₹21.52/order** (-₹631,513.43 total). Night losses stem from average volume (**32.75 orders/store-night** across 896 store-nights) falling below the approximate break-even threshold of **47.2 orders/store-night** (`₹2,300 / ₹48.71`).

---

## 6. Reconciliation & Validation Checks

| Check | Result | Status |
|---|---|---|
| City Night orders sum (`10,070 + 8,973 + 5,239 + 5,061`) | `29,343 == Overall Since-Launch Night` | **PASS** |
| City Night CM Scen A sum | `-631,513.42` vs `-631,513.43` (0.01 rounding) | **PASS** |
| All 28 Stores `All` delivered orders sum | `173,726 == Overall Since-Launch All` | **PASS** |
| Store-Night grid (`16 stores × 56 nights`) | `896` store-nights (`0` zero-order store-nights) | **PASS** |
| Refund 1:1 linkage | `10,005 / 10,005` linked to `DELIVERED` orders | **PASS** |
