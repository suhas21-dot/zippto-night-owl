# Zippto Night Owl v1.1 — Q12 Independent Statistical Robustness Audit

**Audit Scope:** Independent verification of the night `free_delivery` vs. `control` experiment (Q12) using `experiment_assignment.csv`, `data/processed/experiment_assignment_cleaned.csv`, `data/processed/customers_cleaned.csv`, `data/processed/orders_cleaned.csv`, and `data/processed/refunds_cleaned.csv`.  
**Integrity:** All original datasets and prior reports were preserved unmodified.  
**Audit Date:** 2026-12-26

---

## 1. Executive Summary

The Q12 point estimates reported in `reports/09_business_questions_q10_q12.md` (**`0.7467`** vs. **`0.6501`** night orders/assigned user; **`+14.85%`** lift) are **verified and statistically significant** under both parametric (`Welch p = 1.66 × 10⁻¹⁰`) and non-parametric (`Mann-Whitney p = 0.0160`) user-level tests.

Two nuanced findings refine the interpretation of Q12:
1. **Lift is driven by frequency, not new-buyer acquisition:** Buyer conversion (`≥ 1` night order) shows no significant lift (`21.53%` vs. `21.18%`, `p = 0.3773`), whereas repeat rate (`88.11%` vs. `83.26%`, `p = 5.15 × 10⁻¹¹`) and orders per active buyer (`3.47` vs. `3.07`, `p = 2.17 × 10⁻²⁹`) drive nearly the entire gain.
2. **Cannibalization caveat:** Although daytime orders show no statistically significant drop (`+0.95%`, `p = 0.2752`), the 95% confidence interval (`[-0.77%, +2.67%]`) does **not** strictly rule out a small negative effect (up to `-0.77%`). The prior phrasing *"no cannibalization"* should be interpreted as *"no large daytime cannibalization detected (> 0.77%)"*.

---

## 2. Assignment, Balance & Data-Quality Audit

| Check | Result | Test / Metric | Status |
|---|---|---|---|
| Raw vs. cleaned assignment file | Identical (`42,000` rows, `0` nulls, `0` duplicates) | Exact match | **PASS** |
| Assignment date uniformity | `100%` (`42,000 / 42,000`) assigned on `2026-09-28` | Value counts | **PASS** |
| Sample Ratio Mismatch (50:50) | `free_delivery`: `21,098` (50.23%) vs. `control`: `20,902` (49.77%) | `χ² = 0.915`, `p = 0.3389` | **PASS** |
| City balance (4 canonical cities) | Balanced across Bengaluru, Mumbai, Gurugram, Hyderabad | `χ² = 2.406`, `df = 3`, `p = 0.4925` | **PASS** |
| Pre-launch orders A/A check (`day_pre`) | `3.4076` vs. `3.4141` (`diff = -0.0065`) | Welch `p = 0.8257`, MW `p = 0.5467` | **PASS** |
| Signup tenure balance (days pre-launch) | `253.62` vs. `256.57` (`diff = -2.95` days, 95% CI `[-5.16, -0.74]`) | Welch `p = 0.0088`, `d = -0.0256` | **NOTE (Tiny Imbalance)** |
| Observation window & eligibility | `2026-09-28 00:00:28` to `2026-11-22 23:59:33 IST` (`56` days); `0` pre-launch night orders; `0` missing experiment groups | Range & join check | **PASS** |
| Treatment fidelity (`delivery_fee` at night) | `free_delivery`: `15,754 / 15,754` at `₹0.00`; `control`: `13,589 / 13,589` at `₹25.00` | Crosstab (`0` crossover) | **PASS** |

*Data-quality note:* All `42,000` assigned users appear in `customers_cleaned.csv`. A minor statistically significant difference exists in average signup tenure (`2.95` days, `d = -0.0256`), though the effect size is negligible and pre-launch ordering behavior (`day_pre`) is indistinguishable between arms (`p = 0.8257`).

---

## 3. User-Level Statistical Test Results

All metrics are computed at the **assigned-user level** (`n_treat = 21,098`, `n_ctrl = 20,902`), including zero-order users. Because night orders are right-skewed and zero-inflated (`78.47%` zeros in `free_delivery`, `78.82%` in `control`; max `11` orders), both parametric (Welch's *t*-test + delta-method/bootstrap CIs) and non-parametric (Mann-Whitney *U*) tests are reported.

| Metric (Since Launch, per Assigned User) | `free_delivery` Mean (Var) | `control` Mean (Var) | Abs. Diff (95% CI) | Rel. Lift (95% CI) | Welch *p*-value | Mann-Whitney *p*-value | Cohen's *d* |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Night Orders (Primary Q12)** | **0.7467** (2.67) | **0.6501** (2.13) | **+0.0966** `[+0.0670, +0.1262]` | **+14.85%** `[+9.99%, +19.72%]` | `1.66 × 10⁻¹⁰` | `0.0160` | `0.0623` |
| **Day Orders** | 3.4539 (9.66) | 3.4213 (9.12) | +0.0326 `[-0.0260, +0.0912]` | +0.95% `[-0.77%, +2.67%]` | `0.2752` | `0.9189` | `0.0106` |
| **Total Orders (Night + Day)** | **4.2006** (12.38) | **4.0714** (11.21) | **+0.1292** `[+0.0635, +0.1949]` | **+3.17%** `[+1.54%, +4.81%]` | `1.15 × 10⁻⁴` | `0.0177` | `0.0376` |
| **Night Gross GMV (INR)** | ₹355.09 | ₹308.51 | +₹46.57 `[+32.03, +61.11]` | +15.10% | `3.47 × 10⁻¹⁰` | — | `0.0612` |
| **Night Delivery Fee (INR)** | ₹0.00 | ₹16.25 | -₹16.25 `[-16.75, -15.76]` | -100.00% | `< 10⁻³⁰⁰` | — | `-0.6321` |

*Bootstrap verification (10,000 resamples, seed=42) for Night Orders:*  
- Difference 95% CI: **`[+0.0676, +0.1258]`** (matches Welch CI closely).  
- Relative Lift % 95% CI: **`[+10.22%, +19.79%]`** (matches delta-method CI closely).

---

## 4. Mechanism & Subgroup Checks

### 4.1 Acquisition vs. Repeat Frequency
| Metric | `free_delivery` | `control` | Diff (95% CI) | Test / *p*-value |
|---|---:|---:|---:|---:|
| **Night Buyer Conversion (`≥ 1` order)** | 21.53% (`4,542 / 21,098`) | 21.18% (`4,426 / 20,902`) | +0.35 pp `[-0.43, +1.14]` | `z = 0.883`, `p = 0.3773` *(NS)* |
| **Night Repeat Rate (among buyers)** | 88.11% (`4,002 / 4,542`) | 83.26% (`3,685 / 4,426`) | +4.85 pp `[+3.41, +6.30]` | `z = 6.566`, `p = 5.15 × 10⁻¹¹` |
| **Night Orders per Active Buyer** | 3.4685 | 3.0703 | +0.3982 `[+0.3291, +0.4674]` | `t = 11.296`, `p = 2.17 × 10⁻²⁹` |
| **Night Order-Level AOV (Gross GMV)** | ₹475.54 | ₹474.54 | +₹0.99 `[-4.19, +6.18]` | `t = 0.376`, `p = 0.7072` *(NS)* |

### 4.2 City-Level Night Lift (Exploratory Heterogeneity)
| City | `free_delivery` Mean | `control` Mean | Abs. Diff (95% CI) | Rel. Lift % | Welch *p*-value |
|---|---:|---:|---:|---:|---:|
| **Mumbai** | 0.7681 | 0.6503 | +0.1178 `[+0.0636, +0.1720]` | **+18.12%** | `2.05 × 10⁻⁵` |
| **Gurugram** | 0.7654 | 0.6280 | +0.1374 `[+0.0665, +0.2083]` | **+21.88%** | `0.000146` |
| **Bengaluru** | 0.7359 | 0.6646 | +0.0713 `[+0.0208, +0.1219]` | **+10.74%** | `0.00568` |
| **Hyderabad** | 0.7124 | 0.6449 | +0.0675 `[-0.0017, +0.1367]` | **+10.47%** | `0.0558` *(borderline)* |

---

## 5. Statistical Evidence vs. Causal Conclusions & Limitations

1. **Statistical vs. causal framing:** The dataset shows clean assignment balance (`SRM p = 0.3389`, city `p = 0.4925`, pre-launch A/A `p = 0.8257`) and 100% delivery-fee compliance, which is consistent with a randomized controlled trial. However, without external documentation of the randomization code, interference/spillover checks (e.g., household sharing), or blinding procedures, statistical significance alone should be presented as **strong experimental evidence under the assumption of valid randomization**, not unconditional real-world causality.
2. **Daytime cannibalization:** Failing to reject `H₀: diff = 0` for Day orders (`p = 0.2752`) does **not** prove cannibalization is zero. The data rules out *large* cannibalization (> `0.77%` drop), while remaining statistically compatible with effects between **`-0.77%`** and **`+2.67%`**.
3. **Zero-inflation & skew:** Because `~78.6%` of assigned users placed zero night orders, the Mann-Whitney *p*-value (`0.0160`) is much more conservative than Welch's *t*-test (`1.66 × 10⁻¹⁰`), reflecting that the lift is concentrated in repeat order counts rather than across the median user.
4. **Signup tenure imbalance:** The `-2.95` day tenure difference (`p = 0.0088`) is statistically detectable at `n = 42,000` but negligible in magnitude (`d = -0.0256`).
5. **Financial note:** All-else-equal delivery fee waiver (`-₹16.25/user` at night) reduces per-order **Variable Contribution**; scaling free delivery requires checking whether incremental repeat volume covers both waived fees and the `47.2 orders/store-night` fixed-cost break-even threshold.
