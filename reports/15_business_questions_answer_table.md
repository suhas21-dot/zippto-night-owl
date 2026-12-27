# Zippto Night Owl — Consolidated M3 Business Questions Answer Table

**Scope:** Independent recalculation of all 12 questions using the existing raw, cleaned and cost datasets.  
**Official definitions:** Night is 00:00 IST inclusive to 04:00 IST exclusive; Day is all other hours; Since Launch starts 28 September 2026 00:00 IST.  
**Notebook:** `notebooks/zippto_business_questions.ipynb`  
**Execution:** The notebook executed from beginning to end with all 12 validation checks passing.

## Validation Summary

| Question | Final answer | Validation |
|---|---|---|
| 1 | 316,981 delivered orders | PASS |
| 2 | Bengaluru ₹32,123,771.74; Mumbai ₹29,164,027.49; Gurugram ₹17,017,372.66; Hyderabad ₹16,815,852.52 | PASS |
| 3 | Night 29,343 / 173,726 = 16.89% | PASS |
| 4 | Night AOV ₹475.08; Day AOV ₹575.30 | PASS |
| 5 | Night on-time 80.31%; Day on-time 66.58% | PASS |
| 6 | Night variable +₹48.71/order; night operating/net -₹21.52/order; Day variable and operating/net +₹97.17/order | PASS |
| 7 | Hyderabad, -₹52.14/night order under Scenario A | PASS |
| 8 | 85.72% repeat rate | PASS |
| 9 | Night refund rate 2.72%; Day refund rate 1.81% | PASS |
| 10 | 3,685 non-test duplicate rows removed; 3,702 total raw duplicate extra rows including 17 test duplicates | PASS |
| 11 | 102,224 raw UTC rows | PASS |
| 12 | Treatment 0.74671; control 0.65013; lift +14.85% | PASS |

**Cross-check:** Results reconcile to `reports/04_financial_summary.csv`, the existing business-question reports and the Power BI summary CSVs. No financial calculation discrepancy was found. The notebook's report-regex validation for Q10/Q11 was corrected after an initial execution failure; calculation logic was unchanged.

## Shared Data and Calculation Setup

The executed notebook loads:

- `orders.csv` for raw duplicate and UTC identification.
- `data/processed/orders_cleaned.csv` for cleaned delivered orders.
- `data/processed/refunds_cleaned.csv` for 1:1 linked negative refund records.
- `data/processed/experiment_assignment_cleaned.csv` for assigned-user denominators.
- `data/processed/stores_cleaned.csv` and `data/processed/cost_rider_by_hour_cleaned.csv`.
- `cost_sheet.json` for the 22% goods margin, ₹7 packaging cost and ₹2,300 store-night fixed cost.
- `data/rejected/orders_duplicates_excluded.csv` for the non-test duplicate log.
- Existing report and Power BI summary tables for independent reconciliation.

```python
from pathlib import Path
import json
import pandas as pd

ROOT = Path.cwd()
if ROOT.name == "notebooks":
    ROOT = ROOT.parent

raw = pd.read_csv(ROOT / "orders.csv", low_memory=False)
orders = pd.read_csv(ROOT / "data/processed/orders_cleaned.csv", low_memory=False)
refunds = pd.read_csv(ROOT / "data/processed/refunds_cleaned.csv", low_memory=False)
assignments = pd.read_csv(ROOT / "data/processed/experiment_assignment_cleaned.csv", low_memory=False)
stores = pd.read_csv(ROOT / "data/processed/stores_cleaned.csv", low_memory=False)
rider_costs = pd.read_csv(ROOT / "data/processed/cost_rider_by_hour_cleaned.csv", low_memory=False)
dup_log = pd.read_csv(ROOT / "data/rejected/orders_duplicates_excluded.csv", low_memory=False)
cost = json.loads((ROOT / "cost_sheet.json").read_text(encoding="utf-8"))

orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"])
refunds["orig_order_created_at_ist"] = pd.to_datetime(refunds["orig_order_created_at_ist"])

delivered = orders[orders["status"] == "DELIVERED"].copy()
refund_map = refunds.groupby("order_id")["refund_gmv"].sum()
delivered["refund_gmv"] = delivered["order_id"].map(refund_map).fillna(0.0)
delivered["net_gmv"] = delivered["gmv"] + delivered["refund_gmv"]
delivered["ist_hour"] = delivered["created_at_ist"].dt.hour
delivered["segment"] = delivered["ist_hour"].map(lambda h: "Night" if h < 4 else "Day")

launch = pd.Timestamp("2026-09-28 00:00:00+05:30")
end = pd.Timestamp("2026-11-22 23:59:33+05:30")
since_launch = delivered[delivered["created_at_ist"] >= launch].copy()
```

---

## Q1 — Cleaned delivered orders across all 16 weeks

**Original question:** How many delivered orders are there after cleaning (all 16 weeks)?

**Final numerical answer:** **316,981 delivered orders**

**Formula / methodology:** Count cleaned `DELIVERED` rows and verify that `order_id` is unique.

**Executable Pandas query:**

```python
q1 = int(delivered.shape[0])
assert q1 == int(delivered["order_id"].nunique())
```

**Source datasets:** `data/processed/orders_cleaned.csv`.

**Business interpretation:** The cleaned 16-week period contains 316,981 unique fulfilled orders after test-order exclusion and deduplication.

**Validation:** PASS — reconciles to `reports/04_financial_summary.csv`.

---

## Q2 — Net GMV by city since launch, ranked

**Original question:** What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.

**Final numerical answer:**

| Rank | City | Gross GMV | Linked refunds | Net GMV |
|---:|---|---:|---:|---:|
| 1 | Bengaluru | ₹32,768,928.70 | -₹645,156.96 | **₹32,123,771.74** |
| 2 | Mumbai | ₹29,750,190.00 | -₹586,162.51 | **₹29,164,027.49** |
| 3 | Gurugram | ₹17,351,666.92 | -₹334,294.26 | **₹17,017,372.66** |
| 4 | Hyderabad | ₹17,133,019.82 | -₹317,167.30 | **₹16,815,852.52** |

**Formula / methodology:** `Net GMV = GMV + linked negative refund_gmv`, grouped by canonical city and sorted descending.

**Executable Pandas query:**

```python
q2 = (
    since_launch.groupby("city", as_index=False)
    .agg(
        gross_gmv=("gmv", "sum"),
        refund_gmv=("refund_gmv", "sum"),
        net_gmv=("net_gmv", "sum"),
    )
    .sort_values("net_gmv", ascending=False)
    .reset_index(drop=True)
)
q2["rank"] = q2.index + 1
```

**Source datasets:** `data/processed/orders_cleaned.csv`, `data/processed/refunds_cleaned.csv`.

**Business interpretation:** Bengaluru and Mumbai account for the largest post-launch GMV. Refunds are attributed to the original delivered order, preventing refund-processing timestamps from changing the city or launch classification.

**Validation:** PASS — city net GMV sums to ₹95,121,024.41 and reconciles to the overall since-launch report.

---

## Q3 — Percentage of orders classified as night since launch

**Original question:** What share of orders since launch are night orders (%)?

**Final numerical answer:** **16.89%** (`29,343` night orders out of `173,726` total).

**Formula / methodology:** `Night orders / Since-launch delivered orders × 100`; Night uses hour 0–3 IST.

**Executable Pandas query:**

```python
q3_counts = since_launch["segment"].value_counts()
q3_night_share = float(q3_counts["Night"] / len(since_launch) * 100)
```

**Source datasets:** `data/processed/orders_cleaned.csv`.

**Business interpretation:** Approximately one in six post-launch delivered orders occurs in the four-hour night window.

**Validation:** PASS — 29,343 Night + 144,383 Day = 173,726.

---

## Q4 — Night and day average GMV per order

**Original question:** What is the average order value (GMV) of night orders and of day orders since launch?

**Final numerical answer:** **Night ₹475.08**; **Day ₹575.30**.

**Formula / methodology:** Mean of gross `gmv` by segment.

**Executable Pandas query:**

```python
q4 = since_launch.groupby("segment")["gmv"].mean().to_dict()
```

**Source datasets:** `data/processed/orders_cleaned.csv`.

**Business interpretation:** Night baskets are ₹100.22 lower than day baskets, indicating smaller late-night baskets and lower goods-margin generation per order.

**Validation:** PASS — reconciles to the Power BI executive summary and report 04.

---

## Q5 — Night and day on-time delivery percentages

**Original question:** What is the on-time % (delivered within the promised minutes) for night and day orders since launch?

**Final numerical answer:** **Night 80.31%**; **Day 66.58%**.

**Formula / methodology:** `delivered_minutes <= promised_minutes`, with the promised boundary included.

**Executable Pandas query:**

```python
since_launch["is_on_time"] = (
    since_launch["delivered_minutes"] <= since_launch["promised_minutes"]
)
q5 = since_launch.groupby("segment")["is_on_time"].mean().mul(100).to_dict()
```

**Source datasets:** `data/processed/orders_cleaned.csv`.

**Business interpretation:** Night delivery performance exceeds day performance by 13.73 percentage points.

**Validation:** PASS — reconciles to report 04.

---

## Q6 — Contribution margin per order, variable and operating/net

**Original question:** What is the contribution margin per order for night and day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)?

**Final numerical answer:**

| Segment | Variable contribution / order | Operating/net contribution / order |
|---|---:|---:|
| Night | **+₹48.71** | **-₹21.52** |
| Day | **+₹97.17** | **+₹97.17** |

**Refund treatment assumptions:**

- **Scenario A (primary):** follows the literal `cost_sheet.json` formula and does not deduct linked refund GMV from the delivered-order contribution.
- **Scenario B:** deducts 22% of absolute linked refund GMV, representing lost goods margin.
- **Scenario C:** deducts 100% of absolute linked refund GMV.

Scenario A operating/net values are:

- Night: **-₹631,513.43 total**, or **-₹21.52/order**.
- Day: **+₹14,030,313.76 total**, or **+₹97.17/order**.

Scenario B and C night operating/net values are **-₹24.36/order** and **-₹34.44/order**, respectively.

**Formula / methodology:**

- Variable contribution = `0.22 × (GMV - discount) + delivery_fee - hourly_rider_cost - ₹7 packaging`.
- Night operating/net contribution = variable contribution - full store-night fixed cost.
- Fixed cost = `16 night-enabled stores × 56 nights × ₹2,300 = ₹2,060,800`.
- The full store-night grid is generated before allocating the fixed cost, so zero-order nights remain included.

**Executable Pandas query:**

```python
rider_map = rider_costs.set_index("hour")["rider_cost_per_order"]
since_launch["goods_margin"] = (
    cost["gross_margin_on_goods"]
    * (since_launch["gmv"] - since_launch["discount"])
)
since_launch["rider_cost"] = since_launch["ist_hour"].map(rider_map)
since_launch["scenario_a"] = (
    since_launch["goods_margin"]
    + since_launch["delivery_fee"]
    - since_launch["rider_cost"]
    - cost["packaging_cost_per_order"]
)
since_launch["scenario_b"] = (
    since_launch["scenario_a"]
    - cost["gross_margin_on_goods"] * since_launch["refund_gmv"].abs()
)
since_launch["scenario_c"] = (
    since_launch["scenario_a"] - since_launch["refund_gmv"].abs()
)

night_dates = pd.date_range(launch.normalize(), end.normalize(), freq="D")
night_stores = stores.loc[stores["night_enabled"].astype(bool), "store_id"]
store_night_grid = pd.MultiIndex.from_product([night_stores, night_dates])
night_fixed_cost = (
    len(store_night_grid)
    * cost["night_store_cost_per_store_per_night_inr"]
)

q6 = {}
for segment, frame in since_launch.groupby("segment"):
    fixed = night_fixed_cost if segment == "Night" else 0.0
    q6[segment] = {
        "variable_per_order": float(frame["scenario_a"].mean()),
        "operating_per_order": float((frame["scenario_a"].sum() - fixed) / len(frame)),
        "scenario_b_operating_per_order": float((frame["scenario_b"].sum() - fixed) / len(frame)),
        "scenario_c_operating_per_order": float((frame["scenario_c"].sum() - fixed) / len(frame)),
    }
```

**Source datasets:** `data/processed/orders_cleaned.csv`, `data/processed/refunds_cleaned.csv`, `data/processed/stores_cleaned.csv`, `data/processed/cost_rider_by_hour_cleaned.csv`, `cost_sheet.json`.

**Business interpretation:** Night orders are economically positive before fixed costs but negative after the full night-store fixed cost. The loss is driven by 32.75 orders per store-night versus an approximate 47.2-order break-even density.

**Validation:** PASS — Scenario A/B/C totals and per-order values reconcile to report 04 and report 05.

---

## Q7 — City with the most negative night contribution per order

**Original question:** Which city has the most negative contribution margin per night order?

**Final numerical answer:** **Hyderabad, -₹52.14 per night order under Scenario A**.

| City | Night operating/net contribution / order |
|---|---:|
| Bengaluru | -₹1.77 |
| Mumbai | -₹9.41 |
| Gurugram | -₹50.65 |
| Hyderabad | -₹52.14 |

**Formula / methodology:** Allocate the ₹515,200 fixed cost per city across that city's night orders, then calculate `(city variable contribution - city fixed cost) / city night orders`.

**Executable Pandas query:**

```python
night = since_launch[since_launch["segment"] == "Night"].copy()
city_fixed = night_fixed_cost / night["city"].nunique()
q7_city = night.groupby("city").agg(
    orders=("order_id", "count"),
    scenario_a=("scenario_a", "sum"),
)
q7_city["operating_per_order"] = (
    q7_city["scenario_a"] - city_fixed
) / q7_city["orders"]
q7_city = q7_city.sort_values("operating_per_order")
```

**Source datasets:** `data/processed/orders_cleaned.csv`, `data/processed/stores_cleaned.csv`, `cost_sheet.json`.

**Business interpretation:** Hyderabad is the worst city under Scenario A. Its lower night density creates the largest fixed-cost burden per order.

**Validation:** PASS — reconciles to city-level Power BI and report 04 values.

---

## Q8 — Night repeat customer rate

**Original question:** Of customers with at least one night order since launch, what percentage placed 2 or more?

**Final numerical answer:** **85.72%** (`7,687` repeat night customers out of `8,968` night customers).

**Formula / methodology:** Count night orders by customer; repeat rate is the share with 2 or more orders.

**Executable Pandas query:**

```python
night_customer_counts = night.groupby("customer_id")["order_id"].count()
q8 = float((night_customer_counts >= 2).mean() * 100)
```

**Source datasets:** `data/processed/orders_cleaned.csv`.

**Business interpretation:** Night demand is highly habitual among customers who try the service.

**Validation:** PASS — reconciles to report 08.

---

## Q9 — Refunded GMV as percentage of GMV

**Original question:** What is the refund rate (refunded GMV as % of GMV) for night and day orders since launch?

**Final numerical answer:** **Night 2.72%**; **Day 1.81%**.

**Formula / methodology:** `abs(linked refund_gmv) / gross GMV × 100`, grouped by original order's segment.

**Executable Pandas query:**

```python
q9 = since_launch.groupby("segment").apply(
    lambda g: g["refund_gmv"].abs().sum() / g["gmv"].sum() * 100,
    include_groups=False,
).to_dict()
```

**Source datasets:** `data/processed/orders_cleaned.csv`, `data/processed/refunds_cleaned.csv`.

**Business interpretation:** Night refund intensity is 0.91 percentage points higher than day.

**Validation:** PASS — reconciles to report 04 and the Power BI executive summary.

---

## Q10 — Duplicate order rows removed

**Original question:** How many duplicate order rows did you remove?

**Final numerical answer:**

- **3,685 non-test duplicate rows removed** from the analytical cleaning pipeline.
- **3,702 total raw duplicate extra rows** in `orders.csv`.
- Of the 3,702 total, **17 duplicate extra rows occur inside the 917 test rows**.
- Reconciliation: `3,685 + 17 = 3,702`.

**Formula / methodology:** Count duplicate `(order_id, status)` extra rows after `keep="first"` on the raw file; separate test rows before deduplication; compare to the rejected duplicate log.

**Executable Pandas query:**

```python
raw_duplicate_extra = int(
    raw.duplicated(subset=["order_id", "status"], keep="first").sum()
)
test_mask = raw["is_test"].astype(bool)
test_duplicate_extra = int(
    raw.loc[test_mask].duplicated(
        subset=["order_id", "status"], keep="first"
    ).sum()
)
non_test_duplicate_extra = int(len(dup_log))

assert non_test_duplicate_extra + test_duplicate_extra == raw_duplicate_extra
```

**Source datasets:** `orders.csv`, `data/rejected/orders_duplicates_excluded.csv`.

**Business interpretation:** The 3,685 analytical duplicates are the relevant cleaning count. The 3,702 raw count includes 17 duplicate rows that are already excluded by test-order removal, so they must not be double-counted.

**Validation:** PASS — reconciles to report 09 and the cleaning report.

---

## Q11 — Raw rows stamped in UTC

**Original question:** How many raw rows have timestamps stamped in UTC?

**Final numerical answer:** **102,224 raw rows**.

**Formula / methodology:** Count `legacy_pos` rows or raw timestamps ending in `Z`.

**Executable Pandas query:**

```python
q11 = int((raw["source_system"] == "legacy_pos").sum())
assert q11 == int(raw["created_at"].str.endswith("Z").sum())
```

**Source datasets:** `orders.csv`.

**Business interpretation:** 30.04% of raw rows are UTC-stamped. They must be converted to IST before assigning Night/Day.

**Validation:** PASS — reconciles to report 09 and the data-quality audit.

---

## Q12 — Night orders per assigned user and lift

**Original question:** How many night orders per assigned user did the free-delivery group and control group place since launch, and what is the percentage lift?

**Final numerical answer:**

- Free delivery: **15,754 night orders / 21,098 assigned users = 0.74671**.
- Control: **13,589 night orders / 20,902 assigned users = 0.65013**.
- Percentage lift: **+14.85%**.

**Formula / methodology:** Left-join delivered night orders to all assigned users, count orders by experiment group, and divide by all assigned users, including zero-order users.

**Executable Pandas query:**

```python
night_with_group = night.merge(
    assignments[["customer_id", "experiment_group"]],
    on="customer_id",
    how="left",
    validate="many_to_one",
)
night_counts = night_with_group.groupby("experiment_group")["order_id"].count()
assigned_users = assignments.groupby("experiment_group")["customer_id"].nunique()
per_user = night_counts / assigned_users

q12 = {
    "treatment_orders_per_user": float(per_user["free_delivery"]),
    "control_orders_per_user": float(per_user["control"]),
    "lift_pct": float(
        per_user["free_delivery"] / per_user["control"] * 100 - 100
    ),
}
```

**Source datasets:** `data/processed/orders_cleaned.csv`, `data/processed/experiment_assignment_cleaned.csv`.

**Business interpretation:** Free delivery increased night order frequency, but the experiment's economic impact was negative; order lift alone is not a profitability result.

**Validation:** PASS — reconciles to report 09, report 10 and `powerbi_data/free_delivery_experiment.csv`.

---

## Final Independent Audit Conclusion

All 12 questions passed independent validation.

- **No financial result changed.**
- **No original dataset was modified.**
- **No analytics engine was rerun.**
- The reproducible notebook executes from beginning to end.
- The validation harness was corrected for report-text parsing of Q10/Q11; this did not alter any calculation.

