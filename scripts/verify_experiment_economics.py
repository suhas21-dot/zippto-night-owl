
import pandas as pd
import json
from pathlib import Path

# Project root
BASE = Path(__file__).resolve().parent.parent

# Load project data
orders = pd.read_csv(BASE / "data/processed/orders_cleaned.csv")
assignments = pd.read_csv(
    BASE / "data/processed/experiment_assignment_cleaned.csv"
)

with open(BASE / "cost_sheet.json", "r", encoding="utf-8") as f:
    cost_sheet = json.load(f)

# Initial inspection
print("\n--- ORDERS COLUMNS ---")
print(orders.columns.tolist())

print("\n--- ASSIGNMENT COLUMNS ---")
print(assignments.columns.tolist())

print("\n--- COST SHEET ---")
print(json.dumps(cost_sheet, indent=2))

print("\n--- EXPERIMENT ASSIGNMENT SAMPLE ---")
print(assignments.head().to_string())

print("\n--- CLEANED ORDERS SAMPLE ---")
print(orders.head().to_string())

print("\n--- ORDER STATUS COUNTS ---")
print(orders["status"].value_counts())

print("\n--- SOURCE FILE CHECK ---")
print("Orders:", len(orders))
print("Assigned users:", assignments["customer_id"].nunique())
print("Unique order IDs:", orders["order_id"].nunique())

# Supporting data
refunds = pd.read_csv(
    BASE / "data/processed/refunds_cleaned.csv"
)

rider_costs = pd.read_csv(
    BASE / "data/processed/cost_rider_by_hour_cleaned.csv"
)

stores = pd.read_csv(
    BASE / "data/processed/stores_cleaned.csv"
)

print("\n--- REFUND DATA ---")
print("Columns:", refunds.columns.tolist())
print(refunds.head(3).to_string())

print("\n--- RIDER COST DATA ---")
print(rider_costs.to_string(index=False))

print("\n--- STORE DATA ---")
print(stores.head().to_string(index=False))

# Independent economics audit
print("\n--- INDEPENDENT EXPERIMENT ECONOMICS AUDIT ---")

# 1. Convert order timestamps to IST
orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"], utc=True
).dt.tz_convert("Asia/Kolkata")

orders["hour"] = orders["created_at_ist"].dt.hour

# 2. Select delivered night orders since launch
launch_date = pd.Timestamp(
    "2026-09-28", tz="Asia/Kolkata"
)

night = orders[
    (orders["status"] == "DELIVERED")
    & (orders["created_at_ist"] >= launch_date)
    & (orders["hour"].between(0, 3))
].copy()

# 3. Attach experiment assignment
night = night.merge(
    assignments[["customer_id", "experiment_group"]],
    on="customer_id",
    how="left",
    validate="many_to_one"
)

print("\nNight delivered orders:", len(night))
print(
    "Orders without experiment group:",
    night["experiment_group"].isna().sum()
)

# 4. Attach refunds to original orders
refunds["refund_gmv"] = pd.to_numeric(
    refunds["refund_gmv"], errors="coerce"
)

refund_by_order = (
    refunds.groupby("order_id")["refund_gmv"]
    .sum()
    .rename("refund_gmv")
)

night = night.merge(
    refund_by_order,
    left_on="order_id",
    right_index=True,
    how="left",
    validate="one_to_one"
)

night["refund_gmv"] = night["refund_gmv"].fillna(0)
night["refund_abs"] = night["refund_gmv"].abs()

# 5. Attach hourly rider costs
night = night.merge(
    rider_costs,
    on="hour",
    how="left",
    validate="many_to_one"
)

print(
    "Orders without rider cost:",
    night["rider_cost_per_order"].isna().sum()
)

# 6. Calculate contribution scenarios
gross_margin = float(cost_sheet["gross_margin_on_goods"])
packaging_cost = float(cost_sheet["packaging_cost_per_order"])

night["goods_margin"] = (
    gross_margin * (night["gmv"] - night["discount"])
)

# Scenario A: no refund adjustment
night["scenario_a"] = (
    night["goods_margin"]
    + night["delivery_fee"]
    - night["rider_cost_per_order"]
    - packaging_cost
)

# Scenario B: deduct lost goods margin on refunds
night["scenario_b"] = (
    night["scenario_a"]
    - gross_margin * night["refund_abs"]
)

# Scenario C: deduct full refund GMV
night["scenario_c"] = (
    night["scenario_a"]
    - night["refund_abs"]
)

# 7. Summarize by experiment group
group_sizes = (
    assignments.groupby("experiment_group")["customer_id"]
    .nunique()
)

for group, data in night.groupby("experiment_group"):

    users = group_sizes[group]
    order_count = len(data)

    print(f"\nGROUP: {group}")
    print("Assigned users:", users)
    print("Night delivered orders:", order_count)
    print(
        "Orders per assigned user:",
        round(order_count / users, 5)
    )
    print("Gross GMV:", round(data["gmv"].sum(), 2))
    print("Refund GMV:", round(data["refund_gmv"].sum(), 2))
    print("Delivery fees:", round(data["delivery_fee"].sum(), 2))
    print(
        "Rider cost:",
        round(data["rider_cost_per_order"].sum(), 2)
    )
    print(
        "Packaging cost:",
        round(order_count * packaging_cost, 2)
    )

    for scenario in [
        "scenario_a",
        "scenario_b",
        "scenario_c"
    ]:
        total = data[scenario].sum()

        print(
            scenario,
            "total:", round(total, 2),
            "| per assigned user:", round(total / users, 4),
            "| per order:", round(total / order_count, 4)
        )

print("\nIndependent audit calculation complete.")
print("No original project files were modified.")
print("\n--- RANDOMIZED ECONOMIC IMPACT ---")

summary = {}

for group, data in night.groupby("experiment_group"):
    users = group_sizes[group]

    summary[group] = {
        "users": users,
        "orders": len(data),
        "orders_per_user": len(data) / users,
        "contribution_a_per_user": data["scenario_a"].sum() / users,
        "contribution_b_per_user": data["scenario_b"].sum() / users,
        "contribution_c_per_user": data["scenario_c"].sum() / users,
    }

control = summary["control"]
treatment = summary["free_delivery"]

for scenario in ["a", "b", "c"]:
    control_value = control[f"contribution_{scenario}_per_user"]
    treatment_value = treatment[f"contribution_{scenario}_per_user"]

    difference = treatment_value - control_value

    print(
        f"Scenario {scenario.upper()} contribution difference/user:",
        round(difference, 4)
    )

print(
    "\nNight order lift (%):",
    round(
        (
            treatment["orders_per_user"]
            / control["orders_per_user"] - 1
        ) * 100,
        2
    )
)

print(
    "Scenario A estimated impact across treatment users (INR):",
    round(
        (
            treatment["contribution_a_per_user"]
            - control["contribution_a_per_user"]
        ) * treatment["users"],
        2
    )
)
print("\n--- BREAK-EVEN REASSESSMENT ---")

control_cm_user = control["contribution_a_per_user"]
treatment_cm_user = treatment["contribution_a_per_user"]

treatment_cm_order = (
    treatment["contribution_a_per_user"]
    / treatment["orders_per_user"]
)

required_orders_per_user = (
    control_cm_user / treatment_cm_order
)

additional_orders_per_user = (
    required_orders_per_user
    - treatment["orders_per_user"]
)

additional_lift = (
    additional_orders_per_user
    / treatment["orders_per_user"]
) * 100

print("Control contribution/user:", round(control_cm_user, 4))
print("Treatment contribution/user:", round(treatment_cm_user, 4))
print("Treatment contribution/order:", round(treatment_cm_order, 4))
print("Required orders/user:", round(required_orders_per_user, 5))
print("Additional orders/user:", round(additional_orders_per_user, 5))
print("Additional lift over treatment volume (%):", round(additional_lift, 2))