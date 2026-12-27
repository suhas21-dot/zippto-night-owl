# Zippto Night Owl v1.1 — Financial & Analytical Audit Report

**Audited Artifacts:** `scripts/analytics_engine.py`, `reports/04_core_financial_analysis.md`, `reports/04_financial_summary.csv`  
**Audit Date:** 2026-12-26  
**Integrity:** All existing scripts, datasets, and reports were preserved unmodified.

---

## 1. Audit Scorecard (7 Verification Checks)

| # | Audit Check | Status | Verified Result / Finding |
|---|---|---|---|
| **1** | Exact min & max `created_at_ist` in `orders_cleaned.csv` | **PASS** | Overall (`DELIVERED` + `CANCELLED`): `2026-08-03 06:00:31+05:30` to `2026-11-22 23:59:33+05:30`. (`CANCELLED`: `2026-08-03 07:24:45+05:30` to `2026-11-22 23:48:35+05:30`). Note: `refunds_cleaned.refund_created_at_ist` extends to `2026-11-23 05:03:47+05:30` for refunds processed after midnight on Nov 22 orders. |
| **2** | Post-launch end date & inclusive/exclusive filter | **PASS** | Ends **Nov 22** (`2026-11-22 23:59:33+05:30`); **0** orders in `orders_cleaned.csv` fall on `>= 2026-11-23 00:00:00+05:30`. The start filter `created_at_ist >= 2026-09-28 00:00:00+05:30` is **inclusive**, spanning **56 exact calendar days** (8 weeks). |
| **3** | Rider hourly costs use correct IST hour | **PASS** | `ist_hour = created_at_ist.dt.hour` (`0–23` IST) maps cleanly to `cost_rider_by_hour_cleaned.csv` (`0–3`: ₹58; `4–5, 22–23`: ₹42; `6–21`: ₹34). Exact `04:00:00` boundary count is `0`. |
| **4** | 22% margin, delivery fee, ₹7 packaging, rider cost & refunds without double-counting | **PASS** | Verified independently: `0.22 × (gmv - discount) + delivery_fee`, ₹7.00/order packaging, hourly rider cost, and 1:1 `refund_gmv` linkage (`10,005` unique `order_id`s) with `CANCELLED` orders excluded. |
| **5** | ₹2,300 fixed cost applied to exact store-nights | **PASS** | `16` night-enabled stores × `56` nights (`2026-09-28` to `2026-11-22` inclusive) = `896` store-nights × `₹2,300` = **`₹2,060,800.00`** (`₹515,200` per city; `₹128,800` per store). `0` store-nights had zero orders. |
| **6** | Contribution profit vs. operating profit distinction | **FAIL (Terminology Gap)** | `04_core_financial_analysis.md` uses `CM` for profit *after* deducting the `₹2,060,800` fixed night-store cost (following `questions.md` Q6 wording) without explicitly separating **Variable Contribution Profit** (pre-fixed-cost) from **Store Operating / Net Contribution Profit** (post-fixed-cost). |
| **7** | Recalculation of all 3 refund scenarios & CM/order | **PASS** | Independent recalculation matches `04_financial_summary.csv` and `04_core_financial_analysis.md` to `0.01` INR across Night, Day, and All. |

---

## 2. Check #6 Correction: Variable Contribution vs. Operating Profit (Since Launch)

To remove ambiguity in executive presentations, **Variable Contribution** (unit economics before store fixed overhead) and **Store Operating / Net Contribution** (after ₹2,060,800 night-store fixed cost) should be shown side by side:

| Segment (Since Launch) | Orders | Net Revenue (Gross, INR) | Variable Cost (Rider + Pkg, INR) | **Variable Contribution (Pre-Fixed)** | Variable CM / Order | Night Store Fixed Cost (INR) | **Operating / Net CM (Post-Fixed, Scen A)** | Net CM / Order (Scen A) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Night (00–04 IST)** | 29,343 | 3,336,581.57 | 1,907,295.00 | **+1,429,286.57** | **+₹48.71** | 2,060,800.00 | **-631,513.43** | **-₹21.52** |
| **Day (04–24 IST)** | 144,383 | 20,067,264.76 | 6,036,951.00 | **+14,030,313.76** | **+₹97.17** | 0.00 | **+14,030,313.76** | **+₹97.17** |
| **All Orders** | 173,726 | 23,403,846.33 | 7,944,246.00 | **+15,459,600.33** | **+₹88.99** | 2,060,800.00 | **+13,398,800.33** | **+₹77.13** |

*Key insight:* Night orders are **variable-contribution positive** (`+₹48.71/order` in Scenario A), meaning the night segment fails to break even solely because average store-night volume (`29,343 / 896 = 32.75` orders/store-night) is below the fixed-cost breakeven threshold (`₹2,300 / ₹48.71 ≈ 47.2` orders/store-night).

---

## 3. Independent Recalculation of All 3 Refund Scenarios (Since Launch)

| Segment | Orders | Scenario A: Gross Delivered CM / Order | Scenario B: 22% Margin-Adj CM / Order | Scenario C: Full-Refund CM / Order | Matches `04_financial_summary.csv`? |
|---|---:|---:|---:|---:|---|
| **Night** | 29,343 | **-₹21.52** | **-₹24.36** | **-₹34.44** | Exact match |
| **Day** | 144,383 | **+₹97.17** | **+₹94.88** | **+₹86.76** | Exact match |
| **All** | 173,726 | **+₹77.13** | **+₹74.74** | **+₹66.29** | Exact match |

---

## 4. Recommended Figures for the Final Project

1. **Q6 & Q7 Primary Baseline:** Use **Scenario A (Gross Delivered CM)** as the primary answer for `questions.md` Q6 (`Night: -₹21.52`, `Day: +₹97.17`) and Q7 (`Hyderabad: -₹52.14`), because it follows the literal formula in `cost_sheet.json` (*"Net revenue = 22% of (GMV - discount) + delivery fee"*), and present **Scenario B** (`Night: -₹24.36`, `Day: +₹94.88`, `Hyderabad: -₹54.67`) as the sensitivity check for refunded goods margin.
2. **Terminology:** Label `₹1,429,286.57` (`+₹48.71/order`) as **Night Variable Contribution** and `-₹631,513.43` (`-₹21.52/order`) as **Night Operating / Net Contribution (after ₹2,060,800 store fixed cost)**.
3. **Date Window:** State explicitly that Since-Launch covers **2026-09-28 00:00 IST to 2026-11-22 23:59 IST** (**56 calendar days/nights**).
