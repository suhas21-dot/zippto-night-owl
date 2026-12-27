# Zippto Night Owl v1.1 — Financial Terminology Clarification

**Reference:** Audit Check #6 in `reports/05_financial_audit.md`  
**Updated Report:** `reports/04_core_financial_analysis.md`  
**Date:** 2026-12-26

---

## 1. Terminology Distinction

To eliminate ambiguity between order-level unit economics and store-level fixed-cost profitability, financial reporting distinguishes two profit tiers:

1. **Variable Contribution (Pre-Fixed):**  
   Profit remaining after deducting order-level variable costs (hourly rider cost + ₹7 packaging cost) from Net Revenue (`0.22 × (GMV - discount) + delivery_fee`), **before** deducting store-night fixed costs.
2. **Operating / Net Contribution (Post-Fixed):**  
   Variable Contribution **minus** the night-store fixed cost (`₹2,300` per night-enabled store per calendar night). This corresponds to the assignment's Q6/Q7 definition (*"contribution margin per order ... minus rider cost, packaging and night store cost"*).

---

## 2. Independently Verified Night Segment Reconciliation (Since Launch)

| Metric | Total (INR) | Per Order (INR) | Basis |
|---|---:|---:|---|
| **Variable Contribution (Scenario A)** | **+1,429,286.57** | **+₹48.71** | `29,343` night orders (`₹3,336,581.57` net rev − `₹1,907,295.00` var cost) |
| **Night Store Fixed Cost** | **-2,060,800.00** | -₹70.23 | `16` stores × `56` nights (`896` store-nights) × `₹2,300` (`₹20,60,800`) |
| **Operating / Net Contribution (Scenario A)** | **-631,513.43** | **-₹21.52** | Variable Contribution minus Night Store Fixed Cost |
| **Operating / Net Contribution (Scenario B)** | **-714,893.05** | **-₹24.36** | 22% margin-adjusted for `refund_gmv` |
| **Operating / Net Contribution (Scenario C)** | **-1,010,511.71** | **-₹34.44** | 100% `refund_gmv` deducted |

### Break-Even Volume Summary
- **Night average volume:** **32.75 orders/store-night** (`29,343 / 896`)
- **Approximate break-even volume:** **47.2 orders/store-night** (`₹2,300 / ₹48.71`)
- **Takeaway:** Night orders have healthy positive variable unit economics (`+₹48.71/order`); negative operating contribution (`-₹21.52/order`) is driven by fixed-cost under-absorption at current store-night order density.
