
from pathlib import Path
import numpy as np
import pandas as pd


# 1. Load and validate the source data.

project_root = Path(__file__).resolve().parents[1]
source_dir = project_root / "data" / "synthetic"

reports_path = source_dir / "synthetic_reports.csv"
monthly_path = source_dir / "synthetic_monthly_operations.csv"
output_path = source_dir / "synthetic_outcomes.csv"

reports = pd.read_csv(
    reports_path,
    dtype={"report_id": "string", "grant_id": "string"},
    parse_dates=["period_start", "period_end", "submission_date"],
)

monthly = pd.read_csv(
    monthly_path,
    dtype={"metric_id": "string", "grant_id": "string"},
    parse_dates=["reporting_month"],
)

assert len(reports) == 775
assert len(monthly) == 3000
assert reports["report_id"].is_unique
assert monthly["metric_id"].is_unique
assert not monthly.duplicated(["grant_id", "reporting_month"]).any()
assert reports["grant_id"].isin(monthly["grant_id"]).all()
assert reports["period_start"].le(reports["period_end"]).all()

submitted = reports.loc[reports["submission_date"].notna()].copy()
assert len(submitted) == 716
assert submitted["report_status"].isin(["On Time", "Late"]).all()
assert reports.loc[reports["submission_date"].isna(), "report_status"].eq("Overdue").all()

# Keep the output deterministic even if the input CSV row order changes.
submitted = submitted.sort_values("report_id").reset_index(drop=True)
print("Submitted reports:", len(submitted))


# 2. Reconcile attendance to the report's full reporting period.

period_months = submitted[
    ["report_id", "grant_id", "period_start", "period_end"]
].merge(
    monthly[
        [
            "grant_id", "reporting_month",
            "student_sessions_scheduled", "student_sessions_attended"
        ]
    ],
    on="grant_id",
    how="left",
    validate="many_to_many",
)

period_months = period_months.loc[
    period_months["reporting_month"].between(
        period_months["period_start"], period_months["period_end"]
    )
].copy()

attendance = period_months.groupby("report_id", as_index=False).agg(
    months_covered=("reporting_month", "nunique"),
    sessions_scheduled=("student_sessions_scheduled", "sum"),
    sessions_attended=("student_sessions_attended", "sum"),
)

attendance = submitted[
    ["report_id", "grant_id", "period_start", "period_end"]
].merge(attendance, on="report_id", how="left", validate="one_to_one")

# Check that every month in every reporting period was included.
expected_months = (
    (attendance["period_end"].dt.year - attendance["period_start"].dt.year) * 12
    + attendance["period_end"].dt.month
    - attendance["period_start"].dt.month
    + 1
)

assert attendance["months_covered"].eq(expected_months).all()
assert set(expected_months.unique()).issubset({3, 6, 12})
assert attendance["sessions_scheduled"].notna().all()
assert attendance["sessions_attended"].le(attendance["sessions_scheduled"]).all()
assert attendance["sessions_attended"].ge(0).all()

# No attendance rate is defined for a period with zero scheduled sessions.
# This version expects all submitted periods to contain scheduled sessions.
assert attendance["sessions_scheduled"].gt(0).all(), (
    "Some submitted reporting periods have zero scheduled sessions. "
    "Do not report 0% attendance for these periods; review the metric model."
)

attendance["attendance_rate"] = (
    attendance["sessions_attended"] / attendance["sessions_scheduled"]
)

assert attendance["attendance_rate"].between(0, 1).all()
attendance["attendance_rate_rounded"] = attendance["attendance_rate"].round(4)

print("Attendance periods reconciled:", len(attendance))
print("Missing/zero-session periods: 0")


# 3. Simulate assessment growth with a moderate attendance relationship.

rng = np.random.default_rng(2030)

# Fictional modeling parameters, not empirical estimates:
# - 8.5 points expected growth near 87% attendance
# - +0.40 growth points for each 1 percentage-point increase in attendance
# - persistent grant-level random effect, SD 1.5 points
# - report-specific random noise, SD 2.5 points
# - small adjustment for longer observation periods
# - growth capped at 0–20 points and rounded to 1 decimal place

unique_grants = sorted(attendance["grant_id"].unique())

grant_effects = pd.Series(
    rng.normal(loc=0, scale=1.5, size=len(unique_grants)),
    index=unique_grants,
)

period_adjustment = expected_months.map({
    3: 0.0,
    6: 0.8,
    12: 1.4
})

assert period_adjustment.notna().all()

attendance_percentage = 100 * attendance["attendance_rate"]
random_noise = rng.normal(loc=0, scale=2.5, size=len(attendance))

growth = (
    8.5
    + 0.40 * (attendance_percentage - 87.0)
    + attendance["grant_id"].map(grant_effects).astype(float)
    + period_adjustment
    + random_noise
)

attendance["assessment_growth_points"] = np.round(
    np.clip(growth, 0, 20), 1
)

assert attendance["assessment_growth_points"].between(0, 20).all()


# 4. Create two outcome records per submitted report.

outcome_records = []

for record in attendance.itertuples(index=False):

    outcome_records.append({
        "report_id": record.report_id,
        "metric_name": "attendance_rate",
        "metric_unit": "ratio",
        "target_value": 0.90,
        "actual_value": float(record.attendance_rate_rounded),
    })

    outcome_records.append({
        "report_id": record.report_id,
        "metric_name": "assessment_growth_points",
        "metric_unit": "points",
        "target_value": 8.0,
        "actual_value": float(record.assessment_growth_points),
    })

outcomes = pd.DataFrame(outcome_records)

outcomes.insert(
    0,
    "outcome_id",
    [
        f"OUT-{number:06d}"
        for number in range(1, len(outcomes) + 1)
    ],
)

assert len(outcomes) == 1432
assert outcomes["outcome_id"].is_unique
assert not outcomes.duplicated(["report_id", "metric_name"]).any()
assert outcomes["report_id"].isin(submitted["report_id"]).all()
assert outcomes.groupby("report_id").size().eq(2).all()

assert outcomes["metric_name"].value_counts().to_dict() == {
    "attendance_rate": 716,
    "assessment_growth_points": 716,
}


# 5. Independently confirm every exported attendance ratio.

reported_attendance = outcomes.loc[
    outcomes["metric_name"] == "attendance_rate",
    ["report_id", "actual_value"],
].set_index("report_id")["actual_value"].sort_index()

expected_attendance = attendance.set_index("report_id")[
    "attendance_rate"
].round(4).sort_index()

np.testing.assert_allclose(
    reported_attendance.to_numpy(),
    expected_attendance.to_numpy(),
    rtol=0,
    atol=1e-12,
)

assert outcomes["actual_value"].notna().all()


# 6. Export and verify the CSV round trip.

output_path.parent.mkdir(parents=True, exist_ok=True)

outcomes.to_csv(
    output_path,
    index=False
)

saved = pd.read_csv(
    output_path,
    dtype={
        "outcome_id": "string",
        "report_id": "string",
        "metric_name": "string",
        "metric_unit": "string"
    },
)

pd.testing.assert_frame_equal(
    saved,
    outcomes,
    check_dtype=False
)

print("\nOutcome records:", len(saved))

print(
    "Outcome metrics:\n",
    saved["metric_name"].value_counts().to_string()
)

print(
    "\nOverall session-weighted attendance:",
    f"{attendance['sessions_attended'].sum() / attendance['sessions_scheduled'].sum():.1%}"
)

print(
    "Mean assessment growth:",
    f"{attendance['assessment_growth_points'].mean():.2f} points"
)

print(
    "Attendance/growth Pearson correlation:",
    f"{attendance['attendance_rate'].corr(attendance['assessment_growth_points']):.3f}"
)

print(
    "\nFirst 10 outcome records:\n",
    saved.head(10).to_string(index=False)
)

print("\nExport location:", output_path)
print("Final outcome dataset validation passed!")
