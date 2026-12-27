# Zippto Night Owl v1.1 — Business Questions Analysis (Q6–Q9)

**Reused Sources:** `reports/04_financial_summary.csv`, `reports/04_core_financial_analysis.md`, `reports/06_financial_terminology_clarification.md`, `data/processed/orders_cleaned.csv`  
**Scope:** Questions 6–9 only (`DELIVERED` orders since launch: `2026-09-28 00:00:00+05:30` to `2026-11-22 23:59:33+05:30`, **56 calendar days/nights**; `Night` = `00:00–03:59 IST`).

---

## Q6
> **6. What is the contribution margin per order for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)?**

- **Direct Answer (Assignment Definition — Operating / Net Contribution, Scenario A):**
  - **Night:** **`-₹21.52`** per order (`-₹631,513.43` across `29,343` orders)
  - **Day:** **`+₹97.17`** per order (`+₹14,030,313.76` across `144,383` orders)
- **Variable Contribution (Pre-Fixed, Scenario A) for Distinction:**
  - **Night Variable Contribution:** **`+₹48.71`** per order (`+₹1,429,286.57` before `₹2,060,800.00` night-store fixed cost)
  - **Day Variable Contribution:** **`+₹97.17`** per order (`₹0.00` night-store fixed cost)

### Supporting Table & Refund Sensitivity (Since Launch)
| Metric | Night (`00–04 IST`) | Day (`04–24 IST`) | All Since Launch |
|---|---:|---:|---:|
| **Delivered Orders** | 29,343 | 144,383 | 173,726 |
| **Net Revenue (Gross, INR)** | 3,336,581.57 | 20,067,264.76 | 23,403,846.33 |
| **Variable Cost (Rider + ₹7 Pkg, INR)** | 1,907,295.00 | 6,036,951.00 | 7,944,246.00 |
| **Variable Contribution (Pre-Fixed, Scen A)** | **+1,429,286.57** | **+14,030,313.76** | **+15,459,600.33** |
| **Variable Contribution / Order (Scen A)** | **+₹48.71** | **+₹97.17** | **+₹88.99** |
| **Night Store Fixed Cost (`16 × 56 × ₹2,300`)** | 2,060,800.00 | 0.00 | 2,060,800.00 |
| **Operating / Net CM — Scenario A (Gross Delivered)** | **-₹21.52** | **+₹97.17** | **+₹77.13** |
| **Operating / Net CM — Scenario B (22% Refund Margin Adj)** | **-₹24.36** | **+₹94.88** | **+₹74.74** |
| **Operating / Net CM — Scenario C (Full Refund Deducted)** | **-₹34.44** | **+₹86.76** | **+₹66.29** |

- **Business Interpretation:** Night orders are **unit-economically viable before fixed overhead** (`+₹48.71/order` Variable Contribution). However, average night density (`32.75 orders/store-night` across `896` store-nights; `0` zero-order store-nights) falls short of the **`47.2 orders/store-night`** break-even threshold (`₹2,300 / ₹48.71`), resulting in `-₹21.52/order` Operating / Net Contribution.
- **Assumptions & Limitations:** Scenario A follows the literal `cost_sheet.json` formula (`0.22 × (GMV - discount) + delivery_fee`); Scenarios B and C show refund sensitivity.

---

## Q7
> **7. Which city has the most negative contribution margin per night order?**

- **Direct Answer:** **Hyderabad** (`-₹52.14` per night order under Scenario A; `-₹54.67` under Scenario B; `-₹63.64` under Scenario C).

### City Comparison — Night Segment Since Launch (4 Night-Enabled Stores × 56 Nights = ₹515,200 Fixed Cost/City)
| City | Night Orders | Orders / Store-Night | Variable CM / Order (Scen A) | Fixed Cost / Order | **Operating CM / Order (Scen A)** | Scen B | Scen C |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Hyderabad** | 5,061 | 22.59 | +₹49.65 | -₹101.79 | **-₹52.14** | -₹54.67 | -₹63.64 |
| **Gurugram** | 5,239 | 23.39 | +₹47.68 | -₹98.34 | **-₹50.65** | -₹53.49 | -₹63.53 |
| **Mumbai** | 8,973 | 40.06 | +₹48.01 | -₹57.42 | **-₹9.41** | -₹12.34 | -₹22.73 |
| **Bengaluru** | 10,070 | 44.96 | +₹49.39 | -₹51.16 | **-₹1.77** | -₹4.69 | -₹15.06 |

### Store-Level Comparison Context (from `reports/04_financial_summary.csv`)
- **15 of 16** night-enabled stores are operating-CM negative at night under Scenario A (**16 of 16** under Scenarios B & C).
- **Most negative stores:** `SHYD02` (`-₹54.05/order`), `SHYD00` (`-₹53.82/order`), `SGUR00` (`-₹53.13/order`), `SHYD01` (`-₹52.31/order`).
- **Only break-even store (Scen A):** `SBEN01` (`2,588` night orders, `+₹0.25/order` Scen A; `-₹2.61/order` Scen B).
- **Business Interpretation:** Ironically, Hyderabad achieves the **highest** Variable Contribution per night order (`+₹49.65`), yet suffers the worst Operating CM (`-₹52.14`) solely because its night volume (`22.59` orders/store-night) is half of Bengaluru's (`44.96` orders/store-night). Consolidating night operations from 4 stores to 2 stores per city in Hyderabad/Gurugram would double per-store density toward break-even.

---

## Q8
> **8. What is the night repeat rate: of customers with at least one night order since launch, what % placed 2 or more?**

- **Direct Answer:** **`85.72%`** (`7,687` repeat night customers out of `8,968` total night customers since launch).

### Supporting Table (Delivered Night Orders Since Launch)
| City | Night Customers (`1+` Orders) | Repeat Night Customers (`2+` Orders) | **Night Repeat Rate (%)** |
|---|---:|---:|---:|
| **Mumbai** | 2,736 | 2,352 | **85.96%** |
| **Bengaluru** | 3,089 | 2,655 | **85.95%** |
| **Gurugram** | 1,583 | 1,359 | **85.85%** |
| **Hyderabad** | 1,560 | 1,321 | **84.68%** |
| **Overall** | **8,968** | **7,687** | **85.72%** |

*(Mean night orders per night customer: `3.27`; max: `11`; total night orders: `29,343`.)*

- **Business Interpretation:** An `85.72%` repeat rate across all four cities shows strong product-market fit and habitual retention among customers who try night delivery—confirming the core challenge is **top-of-funnel customer acquisition / store-night density**, not retention.
- **Assumptions & Limitations:** Computed on `DELIVERED` night orders (`00:00–03:59 IST`, `>= 2026-09-28 00:00 IST`).

---

## Q9
> **9. What is the refund rate (refunded GMV as % of GMV) for night and for day orders since launch?**

- **Direct Answer:**
  - **Night Refund Rate:** **`2.72%`** (`₹378,998.28 / ₹13,940,154.26`)
  - **Day Refund Rate:** **`1.81%`** (`₹1,503,782.75 / ₹83,063,651.18`)
  *(Overall since-launch refund rate: `1.94%`)*

### Supporting Table (Since Launch)
| Segment | Delivered Orders | Refunded Orders | Gross GMV (INR) | Refunded GMV (INR) | **Refund Rate (% of GMV)** |
|---|---:|---:|---:|---:|---:|
| **Night (`00–04 IST`)** | 29,343 | 1,357 | 13,940,154.26 | -378,998.28 | **2.72%** |
| **Day (`04–24 IST`)** | 144,383 | 4,320 | 83,063,651.18 | -1,503,782.75 | **1.81%** |
| **All** | **173,726** | **5,677** | **97,003,805.44** | **-1,882,781.03** | **1.94%** |

- **Business Interpretation:** Night orders experience a **+0.91 pp higher refund rate** (`2.72%` vs `1.81%`, ~1.5× the day rate), which erodes `₹2.84/order` of goods margin (Scenario B vs Scenario A) and warrants quality/fulfillment checks on late-night picking accuracy.
- **Assumptions & Limitations:** Refunds are attributed to `Night` vs `Day` using `orig_order_created_at_ist` (the original delivered order's timestamp) rather than `refund_created_at_ist`.

---

## Validation & Reconciliation Checks

| Check | Result | Status |
|---|---|---|
| Q6 & Q7 values vs `reports/04_financial_summary.csv` | Exact match across Night, Day, All, and all 4 cities | **PASS** |
| Q6 Variable vs Operating CM reconciliation | `₹1,429,286.57 - ₹2,060,800.00 = -₹631,513.43` (`+₹48.71 - ₹70.23 = -₹21.52`) | **PASS** |
| Q8 customer order sum | `SUM(customer_night_orders) == 29,343` (`8,968` customers) | **PASS** |
| Q9 refund GMV sum | `-₹378,998.28 + (-₹1,503,782.75) = -₹1,882,781.03` | **PASS** |
