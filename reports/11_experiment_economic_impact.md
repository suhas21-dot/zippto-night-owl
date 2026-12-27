# Zippto Night Owl v1.1 — Free-Delivery Experiment Economic Impact Analysis

**Objective:** Determine whether the statistically significant `+14.85%` lift in Night orders from `free_delivery` creates incremental financial value for Zippto.  
**Methodology:** Intent-to-Treat (ITT) user-level comparison across all `42,000` assigned users (`free_delivery`: `21,098`; `control`: `20,902`) over the 56-day post-launch window (`2026-09-28 00:00:00+05:30` to `2026-11-22 23:59:33+05:30`).  
**Integrity:** Reuses audited definitions from `cost_sheet.json`, `04_core_financial_analysis.md`, and `06_financial_terminology_clarification.md`. Original datasets and prior reports were preserved unmodified.

---

## 1. Executive Conclusion

**No — the `free_delivery` experiment is financially value-destructive.**  
Although `free_delivery` increased Night orders by **`+14.85%`** (`+0.0966` orders/user, `p = 1.66 × 10⁻¹⁰`), waiving the `₹25.00` delivery fee cost **`₹393,850.00`** (`₹18.67/assigned user`), which far exceeded the incremental goods margin (`+₹10.05/user`) minus incremental variable fulfillment costs (`+₹6.28/user`).

- **Night Variable Contribution (Scenario A):** **`-₹12.48` per assigned user** (`95% CI: [-₹14.16, -₹10.80]`, `p = 5.50 × 10⁻⁴⁸`), or **`-₹263,247.90`** in implied arm-level variable profit (`₹27.82` vs. `₹40.30` per user).
- **Combined (Night + Day) Variable Contribution (Scenario A):** **`-₹7.47` per assigned user** (`95% CI: [-₹13.77, -₹1.16]`, `p = 0.0204`).
- **Subsidy-Recovery Scenario:** Recovering the full waived `₹393,850.00` delivery-fee subsidy at `+₹37.26` Variable Contribution per `free_delivery` night order requires a **`+77.1%` lift** (`+0.501` incremental orders/user)—more than **5×** the observed `+14.85%` lift. This is not randomized contribution parity.

---

## 2. Night-Order ITT Economics per Assigned User (Since Launch)

*Note:* Waived delivery fees are **not** double-counted; `free_delivery` has `delivery_fee = ₹0.00` in `Net Revenue = 0.22 × (GMV - discount) + delivery_fee`.

| Night Metric (Since Launch) | `free_delivery` Total (INR) | `control` Total (INR) | `free_delivery` / User (`n=21,098`) | `control` / User (`n=20,902`) | Diff / User (95% CI) | Welch *p*-value |
|---|---:|---:|---:|---:|---:|---:|
| **Delivered Night Orders** | 15,754 | 13,589 | 0.7467 | 0.6501 | **+0.0966** `[+0.0670, +0.1262]` | `1.66 × 10⁻¹⁰` |
| **Gross GMV** | 7,491,593.21 | 6,448,561.05 | ₹355.09 | ₹308.51 | +₹46.57 `[+32.03, +61.11]` | `3.47 × 10⁻¹⁰` |
| **Refund GMV (linked)** | -202,636.01 | -176,362.27 | -₹9.60 | -₹8.44 | -₹1.17 `[-2.40, +0.07]` | `0.0637` |
| **Net GMV** | 7,288,957.20 | 6,272,198.78 | ₹345.48 | ₹300.08 | +₹45.40 `[+31.22, +59.59]` | `3.53 × 10⁻¹⁰` |
| **Discounts** | 168,963.30 | 149,115.64 | ₹8.01 | ₹7.13 | +₹0.87 `[+0.38, +1.37]` | `0.00059` |
| **Goods Gross Margin (22%)** | 1,610,978.58 | 1,385,877.99 | ₹76.36 | ₹66.30 | **+₹10.05** `[+6.92, +13.18]` | `3.12 × 10⁻¹⁰` |
| **Delivery Fee Income** | 0.00 | 339,725.00 | ₹0.00 | ₹16.25 | **-₹16.25** `[-16.75, -15.76]` | `< 10⁻³⁰⁰` |
| **Net Revenue (Gross)** | 1,610,978.58 | 1,725,602.99 | ₹76.36 | ₹82.56 | **-₹6.20** `[-9.67, -2.73]` | `0.00046` |
| **Rider Cost (₹58/order)** | 913,732.00 | 788,162.00 | ₹43.31 | ₹37.71 | +₹5.60 `[+3.88, +7.32]` | `1.66 × 10⁻¹⁰` |
| **Packaging Cost (₹7/order)** | 110,278.00 | 95,123.00 | ₹5.23 | ₹4.55 | +₹0.68 `[+0.47, +0.88]` | `1.66 × 10⁻¹⁰` |
| **Total Variable Cost** | 1,024,010.00 | 883,285.00 | ₹48.54 | ₹42.26 | **+₹6.28** `[+4.35, +8.20]` | `1.66 × 10⁻¹⁰` |
| **Variable CM — Scen A (Gross)** | **586,968.58** | **842,317.99** | **₹27.82** | **₹40.30** | **-₹12.48** `[-14.16, -10.80]` | **`5.50 × 10⁻⁴⁸`** |
| **Variable CM — Scen B (22% Ref)** | **542,388.66** | **803,518.29** | **₹25.71** | **₹38.44** | **-₹12.73** `[-14.35, -11.12]` | **`7.31 × 10⁻⁵⁴`** |
| **Variable CM — Scen C (Full Ref)** | **384,332.57** | **665,955.72** | **₹18.22** | **₹31.86** | **-₹13.64** `[-15.38, -11.90]` | **`3.45 × 10⁻⁵³`** |

---

## 3. Day & Combined (Night + Day) ITT Economics

Daytime orders (`04:00–23:59 IST`) were not subject to the night free-delivery treatment. Reporting Day and Combined totals tests whether any daytime variance offsets the Night loss:

| Segment (Since Launch) | `free_delivery` / User | `control` / User | Diff / User (95% CI) | Welch *p*-value |
|---|---:|---:|---:|---:|
| **Day Orders** | 3.4539 | 3.4213 | +0.0326 `[-0.0260, +0.0912]` | `0.2752` |
| **Day Variable CM (Scen A)** | ₹336.55 | ₹331.54 | +₹5.01 `[-1.07, +11.09]` | `0.1062` |
| **Combined Orders (Night + Day)** | 4.2006 | 4.0714 | +0.1292 `[+0.0635, +0.1949]` | `0.000115` |
| **Combined Variable CM (Scen A)** | **₹364.37** | **₹371.84** | **-₹7.47** `[-13.77, -1.16]` | **`0.0204`** |
| **Combined Variable CM (Scen B)** | **₹354.37** | **₹362.12** | **-₹7.75** `[-13.93, -1.57]` | **`0.0140`** |

---

## 4. Store-Night Fixed Costs & Overall Night Operating Contribution

Store-night fixed costs (`16 night-enabled stores × 56 nights × ₹2,300 = ₹2,060,800.00`) are **shared operational overhead** and are **not** arbitrarily allocated between `free_delivery` and `control`:

- **Combined Night Variable Contribution (Scen A):** `₹586,968.58 + ₹842,317.99 =` **`+₹1,429,286.57`** (`+₹48.71/order` across `29,343` orders).
- **Less Night Store Fixed Costs:** **`-₹2,060,800.00`**
- **Overall Night Operating / Net Contribution (Scen A):** **`-₹631,513.43`** (`-₹21.52/order`); Scen B: **`-₹714,893.05`** (`-₹24.36/order`); Scen C: **`-₹1,010,511.71`** (`-₹34.44/order`).

---

## 5. Subsidy Recovery Analysis (Original Calculation — Not Contribution Parity)

This calculation measures the order volume required to recover the full waived delivery-fee subsidy. It is distinct from randomized contribution parity, which is clarified in the independent verification section below.

- **Promotion Subsidy Cost:** `15,754` `free_delivery` night orders × `₹25.00` waived fee = **`₹393,850.00`** (`₹18.67` per assigned user).
- **Per-Order Variable CM:** `free_delivery` earns **`+₹37.26/order`** (Scen A; `₹34.43` Scen B) vs. `control` at **`+₹61.99/order`** (Scen A; `₹59.13` Scen B).
- **Subsidy-Recovery Scenario:** To recover the `₹393,850.00` subsidy at `+₹37.26/order`, the experiment needed **`10,570` incremental night orders** (`+0.5010` orders/user, or **`+77.1%` subsidy-recovery lift** over control's `0.6501` orders/user). This is not the experiment's contribution-parity break-even.
- **Observed Result:** Only **`+0.0966` incremental orders/user** (`+14.85%` lift) were achieved, leaving a net shortfall of **`-₹12.48/assigned user`**.

---

## 6. Reconciliations, Limitations & Business Recommendation

- **Reconciliation (PASS):** `free_delivery` + `control` Night totals equal `04_financial_summary.csv` (`29,343` orders, `₹3,336,581.57` Net Revenue, `₹1,907,295.00` Variable Cost, `+₹1,429,286.57` Variable CM).
- **Limitations:** Observed results reflect a 56-day window with universal `₹25` fee waiver; they do not test targeted subsidies (e.g., free delivery above a minimum basket `GMV >= ₹600` or capped at `₹10`–`₹15`).
- **Recommendation (Projection/Next Test):** Discontinue blanket `₹0` night delivery fees; if retaining a night promo, test **high-AOV-gated free delivery** (e.g., `GMV >= ₹650`) so incremental goods margin (`22%`) offsets the `₹25` fee waiver.
## Independent Economic Verification and Contribution-Parity Clarification

An independent Python audit was performed using cleaned orders, experiment assignments, refund records, hourly rider costs, and the original cost assumptions.

### Verified randomized experiment results

| Metric | Control | Free Delivery |
|---|---:|---:|
| Assigned users | 20,902 | 21,098 |
| Night delivered orders | 13,589 | 15,754 |
| Orders per assigned user | 0.65013 | 0.74671 |
| Scenario A contribution per user | ₹40.2984 | ₹27.8211 |

The free-delivery treatment increased night orders per assigned user by 14.85%, while reducing Scenario A contribution by ₹12.4774 per assigned user.

Estimated Scenario A contribution impact across the 21,098 treatment users: **−₹263,247.90**.

The independent calculations reproduced the existing Scenario A, B and C totals. No missing experiment assignments or hourly rider-cost matches were found.

### Simplified Contribution-Parity Scenario

A contribution-parity scenario was calculated using the control group's contribution per assigned user as the target and the treatment group's average Scenario A contribution per order as the assumed contribution from additional orders.

- Control contribution target: ₹40.2984 per user.
- Treatment contribution: ₹27.8211 per user.
- Treatment contribution per order: ₹37.2584.
- Required treatment order rate: 1.08159 orders per user.
- Current treatment order rate: 0.74671.
- Additional orders required: 0.33489 per user.
- Additional lift over current treatment volume: **44.85%**.

This is a simplified scenario, assuming additional orders retain the treatment group's existing average contribution per order. It is not a causal forecast.

The previously calculated 77.1% figure represents a different calculation based on recovering the full waived delivery-fee subsidy. It should not be described as the randomized contribution-parity requirement.

### Final interpretation

Free delivery successfully increased night order volume, but the observed increase did not compensate for the reduction in contribution per assigned user.

Any future promotion should be evaluated on incremental contribution and profitability, not order growth alone.