
import pandas as pd
from pathlib import Path

# STEP 1: Load cleaned dataset

root = Path(__file__).resolve().parents[1]
file = root / "data/processed/nces_az_schools_clean.csv"

df = pd.read_csv(
    file,
    dtype={"school_id": "string", "agency_id": "string"}
)

print("Dataset dimensions:", df.shape)


# STEP 2: Inspect data types and unique identifiers

print("\nPandas data types:")
print(df.dtypes.to_string())

print("\nSchool and agency cardinality:")

for col in ["school_name", "agency_name", "agency_id"]:
    print(f"{col}: {df[col].nunique()} distinct values")

print("\nMost common agency names:")
print(df["agency_name"].value_counts().head(15))


# STEP 3: Validate school identifiers and names

assert df.shape == (2577, 18)

assert df["school_id"].notna().all()
assert df["school_id"].str.fullmatch(r"\d{12}").all()
assert df["school_id"].is_unique

assert df["agency_id"].notna().all()
assert df["agency_id"].str.fullmatch(r"\d+").all()

for col in ["school_name", "agency_name"]:

    values = df[col].astype("string")

    assert values.notna().all()
    assert values.str.strip().ne("").all()
    assert values.eq(values.str.strip()).all()

print("\nSchool ID and name validation passed!")


# STEP 4: Validate agency ID and name relationships

names_per_agency_id = (
    df.groupby("agency_id")["agency_name"].nunique()
)

ids_per_agency_name = (
    df.groupby("agency_name")["agency_id"].nunique()
)

print("\nAgency IDs linked to multiple names:")
print(names_per_agency_id[names_per_agency_id > 1])

print("\nAgency names linked to multiple IDs:")
print(ids_per_agency_name[ids_per_agency_name > 1])

assert (names_per_agency_id == 1).all()
assert (ids_per_agency_name == 1).all()

print("\nAgency relationship validation passed!")


# STEP 5: Export and inspect distinct names

validation_dir = root / "data/validation"

validation_dir.mkdir(
    parents=True,
    exist_ok=True
)

# Create complete list of distinct school names
unique_school_names = (
    df.groupby("school_name")
    .size()
    .reset_index(name="school_records")
    .sort_values("school_name")
)

unique_school_names.to_csv(
    validation_dir / "unique_school_names.csv",
    index=False
)

print("\nDistinct school names:", len(unique_school_names))

print("\nFirst 20 school names:")
print(unique_school_names.head(20).to_string(index=False))


# Create complete list of agency names and IDs
unique_agencies = (
    df.groupby(["agency_id", "agency_name"])
    .size()
    .reset_index(name="school_records")
    .sort_values(["agency_name", "agency_id"])
)

unique_agencies.to_csv(
    validation_dir / "unique_agencies.csv",
    index=False
)

print("\nDistinct agency ID/name pairs:", len(unique_agencies))

print("\nFirst 20 agencies:")
print(unique_agencies.head(20).to_string(index=False))


# Identify school names shared by multiple records
repeated_names = unique_school_names.loc[
    unique_school_names["school_records"] > 1,
    "school_name"
]

repeated_schools = (
    df[df["school_name"].isin(repeated_names)]
    [
        [
            "school_id",
            "school_name",
            "agency_id",
            "agency_name",
            "county",
            "city"
        ]
    ]
    .sort_values(["school_name", "school_id"])
)

repeated_schools.to_csv(
    validation_dir / "repeated_school_names.csv",
    index=False
)

print("\nSchool names appearing more than once:")
print(len(repeated_names))

print("\nRecords with repeated school names:")
print(len(repeated_schools))


# Flag possible extra whitespace within names
format_flags = df.loc[
    df["school_name"].str.contains(
        r"\s{2,}", regex=True, na=False
    )
    |
    df["agency_name"].str.contains(
        r"\s{2,}", regex=True, na=False
    ),
    [
        "school_id",
        "school_name",
        "agency_id",
        "agency_name"
    ]
]

format_flags.to_csv(
    validation_dir / "name_format_review.csv",
    index=False
)

print("\nNames flagged for whitespace review:")
print(len(format_flags))

print("\nName review files saved to:")
print(validation_dir)


# STEP 6: Validate geographic standardization

assert df["state"].eq("Arizona").all()
assert df["state"].nunique() == 1
assert df["city"].notna().all()

remaining_abbreviations = [
    "San Tan Vly",
    "Prescott Vly",
    "Fountain Hls",
    "Lk Havasu Cty",
    "Litchfield Pk",
    "Apache Jct",
    "St Johns",
    "Corona De Tucson"
]

assert not df["city"].isin(remaining_abbreviations).any()

assert df["city"].nunique() == 198
assert df["county"].nunique() == 15

print("\nGeographic validation passed!")
print("Unique states:", df["state"].nunique())
print("Unique cities:", df["city"].nunique())
print("Unique counties:", df["county"].nunique())


# STEP 7: Examine school operational status

print("\nSchool status distribution:")
print(df["updated_status"].value_counts(dropna=False))


# STEP 8: Investigate missing data by school status

print("\nMissing teacher data by school status:")

print(
    pd.crosstab(
        df["updated_status"],
        df["fte_teachers"].isna()
    )
)

print("\nMissing enrollment data by school status:")

print(
    pd.crosstab(
        df["updated_status"],
        df["total_students"].isna()
    )
)


# STEP 9: Validate NCES special codes

special_codes = ["†", "–", "‡"]

print("\nSpecial codes remaining by column:")
print(df.isin(special_codes).sum())

assert not df.isin(special_codes).any().any()

print("\nSpecial code validation passed!")


# STEP 10: Validate numeric data

for col in ["total_students", "fte_teachers"]:

    assert pd.api.types.is_numeric_dtype(df[col])

    assert (df[col].dropna() >= 0).all()

print("\nNumeric validation passed!")


# STEP 11: Validate reporting-status columns

valid_status = [
    "reported",
    "missing",
    "not_applicable",
    "quality_flagged"
]

for value_col, status_col in [
    ("total_students", "enrollment_data_status"),
    ("fte_teachers", "teacher_data_status")
]:

    assert df[status_col].isin(valid_status).all()

    assert (
        df[value_col].notna()
        == df[status_col].eq("reported")
    ).all()

print("\nReporting-status validation passed!")


# STEP 12: Summarize missing values

print("\nMissing values by column:")
print(df.isna().sum())

print("\nMissing percentages by column:")

print(
    (df.isna().mean() * 100)
    .round(2)
    .sort_values(ascending=False)
)


# STEP 13: Investigate missing FTE among open schools

open_schools = df[
    df["updated_status"] == "1-Open"
].copy()

charter_missing = (
    open_schools
    .groupby("charter_school", dropna=False)
    .agg(
        total_schools=("school_id", "count"),
        missing_fte=(
            "fte_teachers",
            lambda x: x.isna().sum()
        )
    )
)

charter_missing["missing_pct"] = (
    charter_missing["missing_fte"]
    / charter_missing["total_schools"]
    * 100
).round(1)

print("\nMissing teacher FTE by charter status:")
print(charter_missing)

print("\nMissing teacher FTE by school type:")

print(
    open_schools
    .groupby("school_type", dropna=False)["fte_teachers"]
    .apply(lambda x: round(x.isna().mean() * 100, 1))
    .sort_values(ascending=False)
)


# STEP 14: Inspect distinct categorical values

categorical_cols = [
    "updated_status",
    "charter_school",
    "school_type",
    "school_level",
    "locale",
    "lowest_grade",
    "highest_grade",
    "state",
    "county",
    "city",
    "enrollment_data_status",
    "teacher_data_status"
]

for col in categorical_cols:

    print(f"\nColumn: {col}")

    print(
        "Unique values:",
        df[col].nunique(dropna=True)
    )

    print("\nValue counts:")

    print(
        df[col]
        .value_counts(dropna=False)
        .to_string()
    )


# STEP 15: Final validation summary

print("\nFinal dataset dimensions:", df.shape)

print(
    "Unique school IDs:",
    df["school_id"].nunique()
)

print("\nAll automated NCES validation checks passed!")

print(
    "\nReview the exported name files "
    "for any issues requiring manual verification."
)

