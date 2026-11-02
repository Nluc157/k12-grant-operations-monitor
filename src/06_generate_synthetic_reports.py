
from pathlib import Path
import pandas as pd
import numpy as np

# Locate the project and load the synthetic grants dataset.
project_root = Path(__file__).resolve().parents[1]

grants_path = project_root / "data/synthetic/synthetic_grants.csv"

grants = pd.read_csv(
    grants_path,
    dtype={"grant_id": "string", "school_id": "string"},
    parse_dates=["start_date", "end_date"]
)

# Validate the source grants dataset.
assert len(grants) == 250
assert grants["grant_id"].is_unique
assert grants["reporting_frequency"].notna().all()

# Define the number of required reports for each frequency.
reports_per_frequency = {
    "quarterly": 4,
    "semiannual": 2,
    "annual": 1
}

# Create a plan for each grant's reporting obligations.
report_plan = grants[
    ["grant_id", "reporting_frequency"]
].copy()

report_plan["required_reports"] = report_plan[
    "reporting_frequency"
].map(reports_per_frequency)

# Validate that every reporting frequency is recognized.
assert report_plan["required_reports"].notna().all()

# Calculate the total number of required reports.
total_reports = int(report_plan["required_reports"].sum())

assert total_reports == 775

print("Total grants:", len(grants))
print("Total required reports:", total_reports)

print("\nFirst ten reporting plans:")
print(report_plan.head(10).to_string(index=False))

print("\nReports by frequency:")
print(
    report_plan.groupby("reporting_frequency")[
        "required_reports"
    ].sum()
)

print("\nReporting plan validation passed!")


# Define the length of each reporting period in months.
months_per_report = {
    "quarterly": 3,
    "semiannual": 6,
    "annual": 12
}

# Create an empty list to hold reporting records.
report_records = []

# Generate reporting periods for each grant.
for _, grant in grants.iterrows():

    grant_id = grant["grant_id"]
    frequency = grant["reporting_frequency"]

    period_start = grant["start_date"]
    grant_end = grant["end_date"]

    months = months_per_report[frequency]

    while period_start <= grant_end:

        # Calculate the end of the reporting period.
        period_end = min(
            period_start + pd.DateOffset(months=months)
            - pd.Timedelta(days=1),
            grant_end
        )

        # Save the reporting obligation.
        report_records.append({
            "grant_id": grant_id,
            "period_start": period_start,
            "period_end": period_end
        })

        # Move to the next reporting period.
        period_start = period_end + pd.Timedelta(days=1)

# Convert the records into a DataFrame.
reports = pd.DataFrame(report_records)

# FIX: Standardize grant IDs to pandas string data type.
reports["grant_id"] = reports["grant_id"].astype("string")

# Assign a unique identifier to each reporting obligation.
reports.insert(
    0,
    "report_id",
    [f"RPT-{i:04d}" for i in range(1, len(reports) + 1)]
)

# Validate total records and unique report IDs.
assert len(reports) == total_reports
assert reports["report_id"].is_unique

# Ensure every report belongs to an existing grant.
assert reports["grant_id"].isin(grants["grant_id"]).all()

# Validate that every reporting period has valid dates.
assert (
    reports["period_start"] <= reports["period_end"]
).all()

# Verify the correct number of reports per grant.
actual_counts = reports.groupby("grant_id").size()

expected_counts = report_plan.set_index(
    "grant_id"
)["required_reports"]

pd.testing.assert_series_equal(
    actual_counts.sort_index(),
    expected_counts.sort_index(),
    check_names=False
)

# Inspect the generated reports.
print("\nTotal reporting records:", len(reports))
print("Unique report IDs:", reports["report_id"].nunique())
print("Grants represented:", reports["grant_id"].nunique())

print("\nFirst 12 reporting records:")
print(reports.head(12).to_string(index=False))

print("\nReporting period validation passed!")

# Define the reporting deadline policy.
days_until_due = 30

# Calculate each report's submission deadline.
reports["due_date"] = (
    reports["period_end"]
    + pd.Timedelta(days=days_until_due)
)

# Validate that every report has a due date.
assert reports["due_date"].notna().all()

# Ensure deadlines occur after reporting periods end.
assert (
    reports["due_date"] > reports["period_end"]
).all()

# Verify the deadline is exactly 30 calendar days later.
assert (
    reports["due_date"] - reports["period_end"]
).eq(pd.Timedelta(days=30)).all()

# Inspect the reporting deadlines.
print("\nFirst 12 reporting records with deadlines:")
print(reports.head(12).to_string(index=False))

print("\nSubmission deadline validation passed!")


# Create a reproducible random number generator.
rng = np.random.default_rng(2028)

# Simulate submission behavior for every required report.
submission_scenarios = rng.choice(
    ["on_time", "late", "missing"],
    size=len(reports),
    p=[0.80, 0.13, 0.07]
)

# Generate actual submission dates.
submission_dates = []

for i, scenario in enumerate(submission_scenarios):

    if scenario == "on_time":

        # Submit 1–30 days after the reporting period ends.
        days_after_end = int(rng.integers(1, 31))

        submission_date = (
            reports.at[i, "period_end"]
            + pd.Timedelta(days=days_after_end)
        )

    elif scenario == "late":

        # Submit 1–45 days after the deadline.
        days_after_due = int(rng.integers(1, 46))

        submission_date = (
            reports.at[i, "due_date"]
            + pd.Timedelta(days=days_after_due)
        )

    else:

        # No report has been submitted.
        submission_date = pd.NaT

    submission_dates.append(submission_date)

# Add submission dates to the reports DataFrame.
reports["submission_date"] = pd.to_datetime(
    submission_dates
)

# Identify reports that have been submitted.
submitted = reports["submission_date"].notna()

# Validate that submitted reports occur after their periods end.
assert (
    reports.loc[submitted, "submission_date"]
    > reports.loc[submitted, "period_end"]
).all()

# Calculate submission outcomes.
on_time_count = (
    submitted
    & (reports["submission_date"] <= reports["due_date"])
).sum()

late_count = (
    submitted
    & (reports["submission_date"] > reports["due_date"])
).sum()

missing_count = (~submitted).sum()

# Validate that every report belongs to exactly one outcome.
assert (
    on_time_count + late_count + missing_count
) == len(reports)

# Review the results.
print("\nReport submission summary:")
print("Submitted on time:", on_time_count)
print("Submitted late:", late_count)
print("Not submitted:", missing_count)
print("Total reporting obligations:", len(reports))

print("\nFirst 15 reports with submission dates:")
print(reports.head(15).to_string(index=False))

print("\nSubmission date validation passed!")


# Define a fixed date for evaluating report compliance.
as_of_date = pd.Timestamp("2026-11-01")

# Identify reports that were submitted.
submitted = reports["submission_date"].notna()

# Define each compliance condition.
submitted_on_time = (
    submitted
    & (reports["submission_date"] <= reports["due_date"])
)

submitted_late = (
    submitted
    & (reports["submission_date"] > reports["due_date"])
)

overdue = (
    ~submitted
    & (reports["due_date"] < as_of_date)
)

pending = (
    ~submitted
    & (reports["due_date"] >= as_of_date)
)

# Assign compliance statuses based on the conditions.
reports["report_status"] = np.select(
    [
        submitted_on_time,
        submitted_late,
        overdue,
        pending
    ],
    [
        "On Time",
        "Late",
        "Overdue",
        "Pending"
    ],
    default="Unclassified"
)

# Validate that every report has a recognized status.
assert (
    reports["report_status"] != "Unclassified"
).all()

assert reports["report_status"].notna().all()

# Confirm the status counts match the submission outcomes.
status_counts = reports["report_status"].value_counts()

assert status_counts.get("On Time", 0) == on_time_count
assert status_counts.get("Late", 0) == late_count
assert status_counts.get("Overdue", 0) == missing_count
assert status_counts.get("Pending", 0) == 0

# Inspect the final compliance classification.
print("\nCompliance status distribution:")
print(status_counts)

print("\nCompliance status percentages:")
print(
    reports["report_status"]
    .value_counts(normalize=True)
    .mul(100)
    .round(1)
)

print("\nFirst 15 reports with compliance statuses:")
print(reports.head(15).to_string(index=False))

print("\nCompliance status validation passed!")


# Initialize days late to zero for every report.
reports["days_late"] = 0

# Identify late and overdue reports.
late_mask = reports["report_status"] == "Late"
overdue_mask = reports["report_status"] == "Overdue"

# For late submissions, calculate days past the deadline.
reports.loc[late_mask, "days_late"] = (
    reports.loc[late_mask, "submission_date"]
    - reports.loc[late_mask, "due_date"]
).dt.days

# For overdue reports, calculate days overdue as of our snapshot.
reports.loc[overdue_mask, "days_late"] = (
    as_of_date
    - reports.loc[overdue_mask, "due_date"]
).dt.days

# Validate our calculations.
assert reports["days_late"].ge(0).all()

assert reports.loc[
    reports["report_status"] == "On Time",
    "days_late"
].eq(0).all()

assert reports.loc[
    late_mask, "days_late"
].between(1, 45).all()

assert reports.loc[
    overdue_mask, "days_late"
].gt(0).all()

# Inspect late report records.
print("\nFirst ten late reports:")
print(
    reports.loc[
        late_mask,
        ["report_id", "due_date", "submission_date", "days_late"]
    ].head(10).to_string(index=False)
)

# Inspect overdue report records.
print("\nFirst ten overdue reports:")
print(
    reports.loc[
        overdue_mask,
        ["report_id", "due_date", "submission_date", "days_late"]
    ].head(10).to_string(index=False)
)

# Summarize severity by compliance status.
print("\nDays late by compliance status:")
print(
    reports.groupby("report_status")["days_late"]
    .agg(["count", "mean", "max"])
    .round(1)
)

print("\nDays late validation passed!")


# Record the date used to evaluate compliance.
reports["as_of_date"] = as_of_date

# Define the final columns for our reports dataset.
report_columns = [
    "report_id",
    "grant_id",
    "period_start",
    "period_end",
    "due_date",
    "submission_date",
    "report_status",
    "days_late",
    "as_of_date"
]

# Create the output directory if it does not already exist.
output_dir = project_root / "data" / "synthetic"
output_dir.mkdir(parents=True, exist_ok=True)

# Define the CSV output path.
output_path = output_dir / "synthetic_reports.csv"

# Export the completed reports dataset.
reports[report_columns].to_csv(
    output_path,
    index=False,
    date_format="%Y-%m-%d"
)

print("\nSynthetic reports exported successfully!")
print("File location:", output_path)
print("Records exported:", len(reports))
print("Columns exported:", len(report_columns))

# Reload the saved file to validate the export.
saved_reports = pd.read_csv(
    output_path,
    dtype={
        "report_id": "string",
        "grant_id": "string",
        "report_status": "string"
    },
    parse_dates=[
        "period_start",
        "period_end",
        "due_date",
        "submission_date",
        "as_of_date"
    ]
)

# Validate the saved dataset.
assert len(saved_reports) == 775
assert saved_reports["report_id"].is_unique
assert saved_reports["grant_id"].isin(grants["grant_id"]).all()

# Confirm only unsubmitted reports have missing dates.
assert saved_reports["submission_date"].isna().sum() == 59

# Verify the saved compliance status distribution.
assert (
    saved_reports["report_status"].value_counts().to_dict()
    == {
        "On Time": 616,
        "Late": 100,
        "Overdue": 59
    }
)

# Confirm days-late values were preserved exactly.
assert (
    saved_reports["days_late"].to_numpy()
    == reports["days_late"].to_numpy()
).all()

# Confirm the snapshot date is consistent.
assert saved_reports["as_of_date"].eq(as_of_date).all()

print("\nSaved compliance status distribution:")
print(saved_reports["report_status"].value_counts())

print("\nMissing submission dates:",
      saved_reports["submission_date"].isna().sum())

print("\nFinal CSV validation passed!")
