
import pandas as pd
from pathlib import Path


# STEP 1: Define file locations

root = Path(__file__).resolve().parents[1]

raw_file = root / "data/raw/nces_az_public_schools_2024_25.csv"
output_file = root / "data/processed/nces_az_schools_clean.csv"


# STEP 2: Load original NCES dataset

df = pd.read_csv(
    raw_file,
    skiprows=6,
    dtype=str,
    encoding="utf-8-sig"
)

print("Original dimensions:", df.shape)


# STEP 3: Standardize column names

new_names = [
    "school_name",
    "state",
    "school_id",
    "agency_name",
    "agency_id",
    "county",
    "city",
    "school_type",
    "updated_status",
    "charter_school",
    "locale",
    "school_level",
    "lowest_grade",
    "highest_grade",
    "total_students",
    "fte_teachers"
]

if len(df.columns) != len(new_names):
    raise ValueError("Unexpected number of columns")

df.columns = new_names


# STEP 4: Remove unnecessary whitespace

df = df.apply(lambda col: col.str.strip())

for col in ["school_name", "agency_name"]:
    df[col] = df[col].str.replace(
        r"\s+",
        " ",
        regex=True
    )

df = df.replace("", pd.NA)


# STEP 5: Identify and remove NCES footer rows

invalid_id = ~df["school_id"].str.fullmatch(
    r"\d{12}",
    na=False
)

footer_rows = (
    invalid_id
    & df.drop(columns="school_name").isna().all(axis=1)
)

print("\nPotential footer rows:")
print(df.loc[footer_rows, "school_name"].to_string(index=False))

df = df.loc[~footer_rows].copy()


# STEP 6: Validate school identifiers

valid_id = df["school_id"].str.fullmatch(
    r"\d{12}",
    na=False
)

if not valid_id.all():
    raise ValueError("Some school IDs are invalid")

if df["school_id"].duplicated().any():
    raise ValueError("Duplicate school IDs detected")

print("\nSchool ID validation passed!")


# STEP 7: Verify Arizona records

if not df["state"].str.casefold().eq("arizona").all():
    raise ValueError("Non-Arizona records detected")

print("Arizona state validation passed!")


# STEP 8: Standardize geographic names

df["state"] = df["state"].str.title()

df["city"] = df["city"].str.upper()

city_corrections = {
    "SAN TAN VLY": "SAN TAN VALLEY",
    "PRESCOTT VLY": "PRESCOTT VALLEY",
    "FOUNTAIN HLS": "FOUNTAIN HILLS",
    "LK HAVASU CTY": "LAKE HAVASU CITY",
    "LITCHFIELD PK": "LITCHFIELD PARK",
    "APACHE JCT": "APACHE JUNCTION"
}

df["city"] = df["city"].replace(city_corrections)

df["city"] = df["city"].str.title()

city_name_exceptions = {
    "Mcneal": "McNeal",
    "Mcnary": "McNary",
    "St Johns": "St. Johns",
    "Corona De Tucson": "Corona de Tucson"
}

df["city"] = df["city"].replace(city_name_exceptions)

print("\nUnique states:", df["state"].nunique())
print("Unique cities:", df["city"].nunique())


# STEP 9: Preserve NCES reporting-status codes

special_code_labels = {
    "†": "not_applicable",
    "–": "missing",
    "‡": "quality_flagged"
}

for col, status_col in [
    ("total_students", "enrollment_data_status"),
    ("fte_teachers", "teacher_data_status")
]:

    original_values = df[col]

    df[status_col] = (
        original_values
        .map(special_code_labels)
        .fillna("reported")
        .mask(original_values.isna(), "missing")
    )

print("\nEnrollment reporting status:")
print(df["enrollment_data_status"].value_counts())

print("\nTeacher reporting status:")
print(df["teacher_data_status"].value_counts())


# STEP 10: Clean grade information

for col in ["lowest_grade", "highest_grade"]:
    df[col] = df[col].replace(
        list(special_code_labels.keys()),
        pd.NA
    )


# STEP 11: Convert numeric variables

for col in ["total_students", "fte_teachers"]:

    values = df[col].str.replace(
        ",",
        "",
        regex=False
    )

    numeric = pd.to_numeric(
        values,
        errors="coerce"
    )

    unexpected = (
        values.notna()
        & ~values.isin(special_code_labels.keys())
        & numeric.isna()
    )

    if unexpected.any():
        print(values[unexpected].value_counts())

        raise ValueError(
            f"Unexpected nonnumeric values in {col}"
        )

    if (numeric.dropna() < 0).any():
        raise ValueError(
            f"Negative values detected in {col}"
        )

    df[col] = numeric


# STEP 12: Convert student enrollment to whole numbers

reported_enrollment = df["total_students"].dropna()

if not (reported_enrollment % 1 == 0).all():
    raise ValueError(
        "Fractional student counts detected"
    )

df["total_students"] = df["total_students"].astype("Int64")

print("\nStudent enrollment converted to nullable integers.")
print("Total students data type:", df["total_students"].dtype)
print("Teacher FTE data type:", df["fte_teachers"].dtype)


# STEP 13: Save cleaned dataset

output_file.parent.mkdir(
    parents=True,
    exist_ok=True
)

df.to_csv(
    output_file,
    index=False,
    encoding="utf-8"
)


# STEP 14: Final dataset summary

print("\nCleaned dimensions:", df.shape)
print("Unique school IDs:", df["school_id"].nunique())

print("\nFinal data types:")
print(df.dtypes)

print("\nMissing values by column:")
print(df.isna().sum())

print("\nCleaned dataset saved to:")
print(output_file)

print("\nNCES data cleaning complete!")


