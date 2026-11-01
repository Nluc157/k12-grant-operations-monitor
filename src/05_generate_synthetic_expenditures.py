
from pathlib import Path
import pandas as pd
import numpy as np
from decimal import Decimal

# Locate the project and existing synthetic grants dataset.
project_root = Path(__file__).resolve().parents[1]

grants_path = project_root / "data/synthetic/synthetic_grants.csv"

# Load grant records and preserve identifiers as strings.
grants = pd.read_csv(
    grants_path,
    dtype={
        "grant_id": "string",
        "school_id": "string"
    },
    parse_dates=["start_date", "end_date"]
)

# Validate the source dataset before creating expenditures.
assert len(grants) == 250
assert grants["grant_id"].is_unique
assert grants["grant_id"].notna().all()
assert grants["award_amount"].gt(0).all()
assert (grants["start_date"] <= grants["end_date"]).all()

# Display a summary of the available grants.
print("Total grants:", len(grants))
print("Unique grant IDs:", grants["grant_id"].nunique())
print("Total funding awarded: ${:,.0f}".format(
    grants["award_amount"].sum()
))

print("\nFirst five grants:")
print(
    grants[
        ["grant_id", "award_amount", "start_date", "end_date"]
    ].head().to_string(index=False)
)


# Create a reproducible random number generator.
rng = np.random.default_rng(2027)

# Create a transaction plan using the existing grants.
transaction_plan = grants[
    ["grant_id", "award_amount"]
].copy()

# Assign each grant between 10 and 16 transactions.
transaction_plan["planned_transactions"] = rng.integers(
    low=10,
    high=17,
    size=len(transaction_plan)
)

# Validate the number of transactions assigned to each grant.
assert len(transaction_plan) == 250
assert transaction_plan["grant_id"].is_unique
assert transaction_plan["planned_transactions"].between(10, 16).all()

# Calculate the total number of planned expenditure records.
total_transactions = transaction_plan["planned_transactions"].sum()

assert 2500 <= total_transactions <= 4000

# Display the results.
print("\nTransaction plan:")
print(transaction_plan.head(10).to_string(index=False))

print("\nTotal planned transactions:", total_transactions)

print("\nTransaction count summary:")
print(transaction_plan["planned_transactions"].describe())


# Expand each grant into its planned number of expenditure records.
expenditures = pd.DataFrame({
    "grant_id": transaction_plan["grant_id"].repeat(
        transaction_plan["planned_transactions"]
    ).reset_index(drop=True)
})

# Assign a unique expenditure ID to each transaction.
expenditures.insert(
    0,
    "expenditure_id",
    [
        f"EXP-{i:06d}"
        for i in range(1, len(expenditures) + 1)
    ]
)

# Validate the primary and foreign keys.
assert len(expenditures) == total_transactions
assert expenditures["expenditure_id"].is_unique
assert expenditures["grant_id"].isin(grants["grant_id"]).all()

# Confirm actual transaction counts match our plan.
actual_counts = expenditures.groupby("grant_id").size()

expected_counts = transaction_plan.set_index(
    "grant_id"
)["planned_transactions"]

assert actual_counts.sort_index().equals(
    expected_counts.sort_index()
)

# Display the results.
print("\nTotal expenditure records:", len(expenditures))
print("Unique expenditure IDs:", expenditures["expenditure_id"].nunique())
print("Unique grants represented:", expenditures["grant_id"].nunique())

print("\nFirst 15 expenditure records:")
print(expenditures.head(15).to_string(index=False))

print("\nTransactions per grant (first five):")
print(actual_counts.head())


# Confirm all grants use our defined funding year.
funding_start = pd.Timestamp("2025-07-01")
funding_end = pd.Timestamp("2026-06-30")

assert grants["start_date"].eq(funding_start).all()
assert grants["end_date"].eq(funding_end).all()

# Create one date for the beginning of each reporting month.
months = pd.date_range(
    start=funding_start,
    end=funding_end,
    freq="MS"
)

# Define relative transaction activity for each month.
monthly_weights = np.array([
    0.30,  # July
    1.00,  # August
    1.40,  # September
    1.30,  # October
    1.20,  # November
    0.45,  # December
    1.30,  # January
    1.20,  # February
    1.20,  # March
    1.10,  # April
    0.90,  # May
    0.25   # June
])

# Convert weights into probabilities that add up to 1.
monthly_probabilities = monthly_weights / monthly_weights.sum()

# Randomly assign a reporting month to each expenditure.
selected_months = rng.choice(
    months,
    size=len(expenditures),
    p=monthly_probabilities
)

# Randomly select a valid calendar day within each selected month.
transaction_dates = []

for selected_month in selected_months:
    month = pd.Timestamp(selected_month)

    random_day = int(
        rng.integers(1, month.days_in_month + 1)
    )

    transaction_dates.append(
        pd.Timestamp(
            year=month.year,
            month=month.month,
            day=random_day
        )
    )

# Add the transaction dates to our expenditures dataset.
expenditures["transaction_date"] = transaction_dates

# Look up each expenditure's approved grant funding period.
grant_dates = grants.set_index("grant_id")[
    ["start_date", "end_date"]
]

approved_starts = expenditures["grant_id"].map(
    grant_dates["start_date"]
)

approved_ends = expenditures["grant_id"].map(
    grant_dates["end_date"]
)

# Verify all transactions occur within their grant's funding period.
assert expenditures["transaction_date"].notna().all()

assert expenditures["transaction_date"].between(
    approved_starts,
    approved_ends
).all()

# Summarize transaction activity by month.
monthly_counts = expenditures.groupby(
    expenditures["transaction_date"].dt.to_period("M")
).size()

print("\nMonthly transaction distribution:")
print(monthly_counts)

print("\nFirst 15 expenditure records with dates:")
print(expenditures.head(15).to_string(index=False))

print("\nTransaction date validation passed!")


# Define allowable expenditure categories.
expense_categories = [
    "Tutor Personnel",
    "Contracted Services",
    "Materials",
    "Technology",
    "Training",
    "Administration"
]

# Define the probability of selecting each category.
category_probabilities = np.array([
    0.45,  # Tutor Personnel
    0.20,  # Contracted Services
    0.15,  # Materials
    0.10,  # Technology
    0.07,  # Training
    0.03   # Administration
])

# Validate that the probabilities add up to 100%.
assert np.isclose(category_probabilities.sum(), 1.0)

# Assign an expense category to each transaction.
expenditures["expense_category"] = rng.choice(
    expense_categories,
    size=len(expenditures),
    p=category_probabilities
)

# Ensure every grant includes at least one personnel expenditure.
first_transaction_indices = expenditures.groupby(
    "grant_id"
).head(1).index

expenditures.loc[
    first_transaction_indices,
    "expense_category"
] = "Tutor Personnel"

# Validate expense categories.
assert expenditures["expense_category"].notna().all()

assert expenditures["expense_category"].isin(
    expense_categories
).all()

assert expenditures.groupby("grant_id")[
    "expense_category"
].apply(lambda categories: "Tutor Personnel" in categories.values).all()

# Review the category distribution.
print("\nTransactions by expense category:")
print(expenditures["expense_category"].value_counts())

print("\nExpense category percentages:")
print(
    expenditures["expense_category"].value_counts(
        normalize=True
    ).mul(100).round(1)
)

print("\nFirst 15 expenditure records:")
print(expenditures.head(15).to_string(index=False))

print("\nExpense category validation passed!")


# Generate a target budget utilization rate for each grant.
utilization_rates = rng.uniform(
    0.65,
    0.95,
    size=len(transaction_plan)
)

# Calculate total planned spending in integer cents.
transaction_plan["target_spending_cents"] = np.rint(
    transaction_plan["award_amount"].to_numpy()
    * utilization_rates
    * 100
).astype("int64")

# Convert cents to dollars for easier interpretation.
transaction_plan["target_spending"] = (
    transaction_plan["target_spending_cents"] / 100
)

# Calculate the actual target utilization percentage.
transaction_plan["utilization_pct"] = (
    transaction_plan["target_spending"]
    / transaction_plan["award_amount"]
    * 100
)

# Validate that spending targets are positive and below grant awards.
assert (transaction_plan["target_spending_cents"] > 0).all()

assert (
    transaction_plan["target_spending_cents"]
    <= transaction_plan["award_amount"] * 100
).all()

# Display planned spending and utilization rates.
print("\nGrant spending targets:")
print(
    transaction_plan[
        [
            "grant_id",
            "award_amount",
            "target_spending",
            "utilization_pct"
        ]
    ].head(10).to_string(index=False)
)

print("\nTotal planned portfolio spending: ${:,.2f}".format(
    transaction_plan["target_spending"].sum()
))

print("\nBudget utilization summary:")
print(transaction_plan["utilization_pct"].describe())


# Define the relative size of expenditures by category.
category_amount_weights = {
    "Tutor Personnel": 2.0,
    "Contracted Services": 1.5,
    "Technology": 1.2,
    "Materials": 1.0,
    "Training": 0.7,
    "Administration": 0.5
}

# Look up the spending target for each grant.
spending_targets = transaction_plan.set_index(
    "grant_id"
)["target_spending_cents"]

# Create a column to store expenditure amounts in integer cents.
expenditures["amount_spent_cents"] = 0

# Allocate each grant's spending target across its transactions.
for grant_id, group in expenditures.groupby("grant_id", sort=False):

    # Look up the grant's total planned spending.
    target_cents = int(spending_targets.loc[grant_id])

    # Assign weights based on each transaction's expense category.
    category_weights = group["expense_category"].map(
        category_amount_weights
    ).to_numpy(dtype=float)

    # Introduce controlled variation in transaction sizes.
    random_variation = rng.uniform(
        0.7,
        1.3,
        size=len(group)
    )

    weights = category_weights * random_variation

    # Calculate each transaction's share of the spending target.
    allocated_cents = np.floor(
        target_cents * weights / weights.sum()
    ).astype("int64")

    # Assign any leftover cents to the first transaction.
    remainder = target_cents - int(allocated_cents.sum())
    allocated_cents[0] += remainder

    # Save the allocated amounts to the expenditure records.
    expenditures.loc[
        group.index,
        "amount_spent_cents"
    ] = allocated_cents

# Convert integer cents to dollar amounts for reporting.
expenditures["amount_spent"] = (
    expenditures["amount_spent_cents"] / 100
)


# Calculate actual spending per grant using integer cents.
actual_spending = expenditures.groupby(
    "grant_id"
)["amount_spent_cents"].sum().sort_index()

# Retrieve expected spending for comparison.
expected_spending = spending_targets.sort_index()

# Verify every transaction has a positive amount.
assert expenditures["amount_spent_cents"].gt(0).all()

# Verify actual spending matches planned spending exactly.
pd.testing.assert_series_equal(
    actual_spending,
    expected_spending,
    check_names=False
)

# Verify no grant exceeds its authorized funding.
award_limits = (
    grants.set_index("grant_id")["award_amount"] * 100
)

assert actual_spending.le(
    award_limits.reindex(actual_spending.index)
).all()

# Display the completed transaction amounts.
print("\nFirst 15 expenditures with amounts:")
print(expenditures.head(15).to_string(index=False))

print("\nTotal actual synthetic spending: ${:,.2f}".format(
    actual_spending.sum() / 100
))

print("\nSpending by expense category:")
print(
    expenditures.groupby("expense_category")[
        "amount_spent"
    ].sum().round(2)
)

print("\nFinancial reconciliation passed!")


# Define the final expenditure dataset columns.
expenditure_columns = [
    "expenditure_id",
    "grant_id",
    "transaction_date",
    "expense_category",
    "amount_spent"
]

# Create the synthetic data directory if it does not exist.
output_dir = project_root / "data" / "synthetic"
output_dir.mkdir(parents=True, exist_ok=True)

# Define the CSV output location.
output_path = output_dir / "synthetic_expenditures.csv"

# Export dollar amounts with exactly two decimal places.
expenditures[expenditure_columns].to_csv(
    output_path,
    index=False,
    date_format="%Y-%m-%d",
    float_format="%.2f"
)

print("\nSynthetic expenditures exported successfully!")
print("File location:", output_path)
print("Records exported:", len(expenditures))
print("Columns exported:", len(expenditure_columns))


# Reload the CSV, preserving identifiers and decimal precision.
saved_expenditures = pd.read_csv(
    output_path,
    dtype={
        "expenditure_id": "string",
        "grant_id": "string"
    },
    parse_dates=["transaction_date"],
    converters={"amount_spent": Decimal}
)

# Convert the exported dollar amounts back to integer cents.
saved_expenditures["amount_spent_cents"] = (
    saved_expenditures["amount_spent"]
    .map(lambda amount: int(amount * 100))
)

# Validate record counts and primary/foreign keys.
assert len(saved_expenditures) == 3238
assert saved_expenditures["expenditure_id"].is_unique
assert saved_expenditures["grant_id"].isin(grants["grant_id"]).all()

# Validate categories, dates, and transaction amounts.
assert saved_expenditures["expense_category"].isin(
    expense_categories
).all()

assert saved_expenditures["amount_spent_cents"].gt(0).all()

saved_starts = saved_expenditures["grant_id"].map(
    grant_dates["start_date"]
)

saved_ends = saved_expenditures["grant_id"].map(
    grant_dates["end_date"]
)

assert saved_expenditures["transaction_date"].between(
    saved_starts,
    saved_ends
).all()

# Reconcile the actual saved amounts with each grant's spending target.
saved_totals = saved_expenditures.groupby(
    "grant_id"
)["amount_spent_cents"].sum().sort_index()

pd.testing.assert_series_equal(
    saved_totals,
    expected_spending,
    check_names=False
)

# Ensure no grant exceeds its award after export.
assert saved_totals.le(
    award_limits.reindex(saved_totals.index)
).all()

print("\nExport validation passed!")
print("Total saved expenditures:", len(saved_expenditures))
print("Total saved spending: ${:,.2f}".format(
    saved_totals.sum() / 100
))

print("\nFirst five saved records:")
print(
    saved_expenditures[expenditure_columns]
    .head()
    .to_string(index=False)
)

