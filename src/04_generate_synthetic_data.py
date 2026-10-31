
from pathlib import Path
from datetime import date, timedelta
import pandas as pd
import numpy as np

# Locate the project and load the cleaned NCES dataset.
project_root = Path(__file__).resolve().parents[1]

file_path = project_root / "data/processed/nces_az_schools_clean.csv"

schools = pd.read_csv(
    file_path,
    dtype={"school_id": "string"}
)

# Select schools that meet our grant eligibility requirements.
eligible_schools = schools[
    (schools["updated_status"] == "1-Open")
    & (schools["school_type"] == "1-Regular school")
    & (schools["enrollment_data_status"] == "reported")
    & (schools["total_students"] >= 100)
].copy()

print("Total NCES schools:", len(schools))
print("Eligible schools:", len(eligible_schools))
print("Unique eligible school IDs:", eligible_schools["school_id"].nunique())

# Randomly select 200 eligible schools for the synthetic grant portfolio.
selected_schools = eligible_schools.sample(
    n=200,
    random_state=42
).copy()

# Verify the selected schools have unique identifiers.
assert selected_schools["school_id"].is_unique

# Display a summary of the selection.
print("\nSelected schools:", len(selected_schools))
print("Unique selected school IDs:", selected_schools["school_id"].nunique())

print("\nFirst five selected schools:")
print(selected_schools[["school_id", "school_name", "total_students"]].head())

# Create a reproducible random number generator.
rng = np.random.default_rng(2026)

# Give each of the 200 selected schools one grant.
grant_school_ids = selected_schools["school_id"].tolist()

# Select 50 different schools to receive a second grant.
additional_school_ids = rng.choice(
    grant_school_ids,
    size=50,
    replace=False
).tolist()

grant_school_ids.extend(additional_school_ids)

# Create a unique grant ID for every award.
grants = pd.DataFrame({
    "grant_id": [
        f"G-{i:04d}" for i in range(1, 251)
    ],
    "school_id": grant_school_ids
})

# Validate primary and foreign key relationships.
assert len(grants) == 250
assert grants["grant_id"].is_unique
assert grants["school_id"].nunique() == 200
assert grants["school_id"].isin(selected_schools["school_id"]).all()

print("\nTotal synthetic grants:", len(grants))
print("Schools receiving grants:", grants["school_id"].nunique())

print("\nFirst five grant assignments:")
print(grants.head())

# Define the educational programs supported by the synthetic grants.
program_areas = [
    "Literacy Tutoring",
    "Mathematics Tutoring",
    "STEM Tutoring",
    "College & Career Readiness",
    "Specialized Academic Support"
]

# Look up each school's highest grade in the real NCES dataset.
school_highest_grades = selected_schools.set_index(
    "school_id"
)["highest_grade"].to_dict()

# College & Career Readiness is available only at schools offering grades 9–12.
high_school_grades = {
    "9th Grade",
    "10th Grade",
    "11th Grade",
    "12th Grade"
}

# Assign eligible programs; do not repeat a program at the same school.
assigned_programs = {}
grant_programs = []

for school_id in grants["school_id"]:
    previous_programs = assigned_programs.get(school_id, set())

    available_programs = [
        program for program in program_areas
        if program not in previous_programs
        and (
            program != "College & Career Readiness"
            or school_highest_grades[school_id] in high_school_grades
        )
    ]

    selected_program = rng.choice(available_programs)
    grant_programs.append(selected_program)
    assigned_programs.setdefault(school_id, set()).add(selected_program)

# Add the program category as a new column.
grants["program_area"] = grant_programs

# Confirm each grant has a program category.
assert grants["program_area"].notna().all()

# Confirm no school receives two grants for the same program.
assert not grants.duplicated(
    subset=["school_id", "program_area"]
).any()

# Validate the grade rule for College & Career Readiness grants.
college_grants = grants[
    grants["program_area"] == "College & Career Readiness"
]
assert college_grants["school_id"].map(
    school_highest_grades
).isin(high_school_grades).all()

# Confirm the expected distribution of grants per school.
grants_per_school = grants.groupby("school_id").size()

assert (grants_per_school == 1).sum() == 150
assert (grants_per_school == 2).sum() == 50

print("\nProgram eligibility validation passed!")
print("College & Career Readiness grants:", len(college_grants))

print("\nSynthetic grants with program assignments:")
print(grants.head(10).to_string(index=False))

print("\nGrants by program:")
print(grants["program_area"].value_counts())

# Define allowable award ranges for each educational program.
award_ranges = {
    "Literacy Tutoring": (75_000, 180_000),
    "Mathematics Tutoring": (75_000, 180_000),
    "STEM Tutoring": (100_000, 250_000),
    "College & Career Readiness": (90_000, 220_000),
    "Specialized Academic Support": (100_000, 230_000)
}

# Generate grant amounts in increments of $1,000.
award_amounts = []

for program in grants["program_area"]:
    minimum, maximum = award_ranges[program]

    award = int(
        rng.integers(
            minimum // 1000,
            maximum // 1000 + 1
        ) * 1000
    )

    award_amounts.append(award)

# Add award amounts to the grants table.
grants["award_amount"] = award_amounts

# Validate that award amounts follow our funding rules.
assert grants["award_amount"].notna().all()
assert grants["award_amount"].between(75_000, 250_000).all()

for program, (minimum, maximum) in award_ranges.items():
    program_awards = grants.loc[
        grants["program_area"] == program,
        "award_amount"
    ]
    assert program_awards.between(minimum, maximum).all()

# Display the results.
print("\nGrants with award amounts:")
print(grants.head(10).to_string(index=False))

print("\nPortfolio financial summary:")
print("Total funding awarded: ${:,.0f}".format(grants["award_amount"].sum()))
print("Average grant award: ${:,.0f}".format(grants["award_amount"].mean()))
print("Smallest grant: ${:,.0f}".format(grants["award_amount"].min()))
print("Largest grant: ${:,.0f}".format(grants["award_amount"].max()))

# Define the fictional grant award and funding periods.
award_window_start = date(2025, 4, 1)
award_window_end = date(2025, 6, 30)

funding_start = date(2025, 7, 1)
funding_end = date(2026, 6, 30)

# Generate award dates within the approved window.
number_of_days = (award_window_end - award_window_start).days + 1

award_offsets = rng.integers(
    0,
    number_of_days,
    size=len(grants)
)

grants["award_date"] = [
    award_window_start + timedelta(days=int(offset))
    for offset in award_offsets
]

# Assign the same funding period to every grant.
grants["start_date"] = funding_start
grants["end_date"] = funding_end

# Establish the number of grants requiring each reporting frequency.
reporting_frequencies = (
    ["quarterly"] * 150
    + ["semiannual"] * 75
    + ["annual"] * 25
)

# Randomly distribute reporting requirements across grants.
grants["reporting_frequency"] = rng.permutation(
    reporting_frequencies
)

# Validate the grant dates and reporting frequencies.
assert grants["award_date"].between(
    award_window_start, award_window_end
).all()

assert (grants["award_date"] < grants["start_date"]).all()
assert (grants["start_date"] < grants["end_date"]).all()

assert grants["reporting_frequency"].value_counts().to_dict() == {
    "quarterly": 150,
    "semiannual": 75,
    "annual": 25
}

# Review the completed fields.
print("\nGrants with dates and reporting requirements:")
print(grants.head(10).to_string(index=False))

print("\nReporting frequency distribution:")
print(grants["reporting_frequency"].value_counts())

# Look up each grant recipient's real NCES enrollment.
school_enrollment = grants["school_id"].map(
    selected_schools.set_index("school_id")["total_students"]
).astype(int)

# Generate a fictional target participation rate for each grant.
participation_rates = rng.uniform(
    0.08,
    0.25,
    size=len(grants)
)

# Calculate the initial student participation targets.
initial_targets = np.rint(
    school_enrollment.to_numpy() * participation_rates
).astype(int)

# Apply the minimum and maximum participation rules.
target_students = np.clip(initial_targets, 20, 150)

# Ensure targets never exceed the school's enrollment.
grants["target_students"] = np.minimum(
    target_students,
    school_enrollment.to_numpy()
)

# Validate the participation targets.
assert grants["target_students"].notna().all()
assert grants["target_students"].between(20, 150).all()
assert (
    grants["target_students"].to_numpy()
    <= school_enrollment.to_numpy()
).all()

# Display sample targets alongside reference enrollment.
preview = grants[
    ["grant_id", "school_id", "program_area", "target_students"]
].head(10).copy()

preview["nces_reference_enrollment"] = school_enrollment.head(10).to_numpy()

print("\nGrant student participation targets:")
print(preview.to_string(index=False))

print("\nTarget student summary:")
print(grants["target_students"].describe())

# Define the final column order for our synthetic grants dataset.
grant_columns = [
    "grant_id",
    "school_id",
    "program_area",
    "award_amount",
    "award_date",
    "start_date",
    "end_date",
    "reporting_frequency",
    "target_students"
]

grants = grants[grant_columns]

# Create a directory for synthetic datasets.
output_dir = project_root / "data" / "synthetic"
output_dir.mkdir(parents=True, exist_ok=True)

# Export the validated grants dataset.
output_path = output_dir / "synthetic_grants.csv"

grants.to_csv(output_path, index=False)

print("\nSynthetic grants exported successfully!")
print("File location:", output_path)
print("Records exported:", len(grants))
print("Columns exported:", len(grants.columns))

# Reload the CSV to verify the exported data.
saved_grants = pd.read_csv(
    output_path,
    dtype={"school_id": "string", "grant_id": "string"}
)

# Validate the exported file.
assert len(saved_grants) == 250
assert len(saved_grants.columns) == 9
assert saved_grants["grant_id"].is_unique
assert saved_grants["school_id"].str.len().eq(12).all()
assert saved_grants["school_id"].isin(schools["school_id"]).all()

# Verify the grade rule and per-program award limits survived the CSV export.
saved_college_grants = saved_grants[
    saved_grants["program_area"] == "College & Career Readiness"
]
assert saved_college_grants["school_id"].map(
    school_highest_grades
).isin(high_school_grades).all()

for program, (minimum, maximum) in award_ranges.items():
    saved_awards = saved_grants.loc[
        saved_grants["program_area"] == program,
        "award_amount"
    ]
    assert saved_awards.between(minimum, maximum).all()

print("\nExport validation passed!")
print("First five saved records:")
print(saved_grants.head().to_string(index=False))
