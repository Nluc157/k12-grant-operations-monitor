
from pathlib import Path
import math
import numpy as np
import pandas as pd


# 1. Load the synthetic grants dataset.

project_root = Path(__file__).resolve().parents[1]

grants_path = (
    project_root / "data/synthetic/synthetic_grants.csv"
)

output_path = (
    project_root
    / "data/synthetic/synthetic_monthly_operations.csv"
)

grants = pd.read_csv(
    grants_path,
    dtype={
        "grant_id": "string",
        "school_id": "string"
    },
    parse_dates=["start_date", "end_date"]
)

# Validate the parent dataset.
assert len(grants) == 250
assert grants["grant_id"].is_unique
assert grants["grant_id"].notna().all()
assert grants["target_students"].notna().all()
assert grants["target_students"].ge(20).all()

assert grants["start_date"].eq(
    pd.Timestamp("2025-07-01")
).all()

assert grants["end_date"].eq(
    pd.Timestamp("2026-06-30")
).all()

print("Grants loaded:", len(grants))
print("Parent grant validation passed!")


# 2. Define reproducible generation rules.

rng = np.random.default_rng(2029)

# Each month has an activity probability and
# an expected fraction of participating students.
# Summer and winter months have lower activity.

seasonality = {
    7: (0.20, 0.40),
    8: (0.90, 0.70),
    9: (0.98, 0.88),
    10: (0.98, 0.95),
    11: (0.96, 0.88),
    12: (0.62, 0.48),
    1: (0.91, 0.78),
    2: (0.96, 0.91),
    3: (0.93, 0.85),
    4: (0.97, 0.96),
    5: (0.89, 0.79),
    6: (0.30, 0.40)
}


# 3. Generate monthly operational records.

monthly_records = []

for _, grant in grants.iterrows():

    grant_id = grant["grant_id"]
    target_students = int(grant["target_students"])

    months = pd.date_range(
        start=grant["start_date"],
        end=grant["end_date"],
        freq="MS"
    )

    assert len(months) == 12

    for month in months:

        activity_probability, participation_fraction = (
            seasonality[month.month]
        )

        # Decide whether tutoring occurred this month.
        is_active = (
            rng.random() < activity_probability
        )

        if is_active:

            activity_status = "active"

            # Estimate distinct monthly participants.
            students_served = int(round(
                target_students
                * participation_fraction
                * rng.uniform(0.80, 1.07)
            ))

            # Keep participation within the grant target.
            students_served = max(
                1,
                min(target_students, students_served)
            )

            # Generate a tutor count based on caseload.
            approximate_caseload = int(
                rng.integers(10, 19)
            )

            active_tutors = max(
                3,
                min(
                    15,
                    math.ceil(
                        students_served / approximate_caseload
                    )
                )
            )

            # Schedule 2–6 sessions per student.
            sessions_per_student = int(
                rng.integers(2, 7)
            )

            sessions_scheduled = (
                students_served * sessions_per_student
            )

            # Simulate tutoring session attendance.
            attendance_fraction = rng.uniform(
                0.78, 0.96
            )

            sessions_attended = int(round(
                sessions_scheduled * attendance_fraction
            ))

            # Keep attendance between 75% and 98%.
            sessions_attended = max(
                math.ceil(0.75 * sessions_scheduled),
                min(
                    math.floor(0.98 * sessions_scheduled),
                    sessions_attended
                )
            )

        else:

            # No tutoring services occurred this month.
            activity_status = "no_sessions"
            active_tutors = 0
            students_served = 0
            sessions_scheduled = 0
            sessions_attended = 0

        monthly_records.append({
            "grant_id": grant_id,
            "reporting_month": month,
            "activity_status": activity_status,
            "active_tutors": active_tutors,
            "students_served": students_served,
            "student_sessions_scheduled": sessions_scheduled,
            "student_sessions_attended": sessions_attended
        })


# 4. Create the monthly operations DataFrame.

monthly = pd.DataFrame(monthly_records)

monthly.insert(
    0,
    "metric_id",
    [
        f"MET-{i:06d}"
        for i in range(1, len(monthly) + 1)
    ]
)

# Standardize identifier and category data types.
monthly["metric_id"] = (
    monthly["metric_id"].astype("string")
)

monthly["grant_id"] = (
    monthly["grant_id"].astype("string")
)

monthly["activity_status"] = (
    monthly["activity_status"].astype("string")
)


# 5. Validate structure and grant relationships.

assert len(monthly) == 3000
assert monthly["metric_id"].is_unique

assert monthly["grant_id"].isin(
    grants["grant_id"]
).all()

assert monthly["grant_id"].nunique() == 250

# Each grant must have exactly 12 monthly records.
assert monthly.groupby(
    "grant_id"
).size().eq(12).all()

# Ensure no duplicate grant-month combinations.
assert not monthly.duplicated(
    subset=["grant_id", "reporting_month"]
).any()

# Validate that every month belongs to the funding year.
expected_months = pd.date_range(
    "2025-07-01",
    "2026-06-01",
    freq="MS"
)

assert monthly["reporting_month"].isin(
    expected_months
).all()

print("\nMonthly structure validation passed!")


# 6. Validate operational measurements.

count_columns = [
    "active_tutors",
    "students_served",
    "student_sessions_scheduled",
    "student_sessions_attended"
]

# Validate that counts are present and nonnegative.
assert monthly[count_columns].notna().all().all()
assert monthly[count_columns].ge(0).all().all()

# Attendance cannot exceed scheduled sessions.
assert (
    monthly["student_sessions_attended"]
    <= monthly["student_sessions_scheduled"]
).all()

# Monthly participants cannot exceed the grant target.
target_lookup = grants.set_index(
    "grant_id"
)["target_students"]

assert (
    monthly["students_served"]
    <= monthly["grant_id"].map(target_lookup)
).all()

active = monthly["activity_status"] == "active"

inactive = (
    monthly["activity_status"] == "no_sessions"
)

# All activity statuses must be recognized.
assert (active | inactive).all()

# Active months require tutors, students, and sessions.
assert monthly.loc[
    active, "active_tutors"
].between(3, 15).all()

assert monthly.loc[
    active, "students_served"
].gt(0).all()

assert monthly.loc[
    active, "student_sessions_scheduled"
].gt(0).all()

# Inactive months must have zero operational activity.
assert monthly.loc[
    inactive, count_columns
].eq(0).all().all()

# Validate attendance rates for active months.
attendance_rates = (
    monthly.loc[active, "student_sessions_attended"]
    / monthly.loc[active, "student_sessions_scheduled"]
)

assert attendance_rates.between(
    0.75, 0.98
).all()

print("\nOperational measurements validation passed!")


# 7. Export the dataset.

output_path.parent.mkdir(
    parents=True,
    exist_ok=True
)

monthly.to_csv(
    output_path,
    index=False,
    date_format="%Y-%m-%d"
)

print("\nSynthetic monthly operations exported!")
print("File location:", output_path)
print("Records exported:", len(monthly))
print("Columns exported:", len(monthly.columns))


# 8. Reload and validate the exported CSV.

saved_monthly = pd.read_csv(
    output_path,
    dtype={
        "metric_id": "string",
        "grant_id": "string",
        "activity_status": "string"
    },
    parse_dates=["reporting_month"]
)

# Confirm the exported CSV matches the original DataFrame.
pd.testing.assert_frame_equal(
    saved_monthly,
    monthly,
    check_dtype=False
)

print("\nSaved activity status distribution:")
print(
    saved_monthly["activity_status"].value_counts()
)

print("\nActive grants by month:")
print(
    saved_monthly.groupby(
        "reporting_month"
    )["activity_status"].apply(
        lambda statuses: (statuses == "active").sum()
    )
)

print("\nFirst 15 monthly operations records:")
print(
    saved_monthly.head(15).to_string(index=False)
)

print("\nFinal CSV validation passed!")
