
import pandas as pd

# Load the NCES dataset
df = pd.read_csv(
    "data/raw/nces_az_public_schools_2024_25.csv",
    skiprows=6,
    dtype=str,
    encoding="utf-8-sig"
)

# Examine dataset structure
print("Dataset dimensions:", df.shape)

print("\nColumn names:")
for column in df.columns:
    print(column)

print("\nFirst 5 schools:")
print(df.head())


# DATA QUALITY ASSESSMENT

# 1. Missing values
print("\nMissing values by column:")
print(df.isna().sum().sort_values(ascending=False))

# 2. Duplicate records
print("\nDuplicate rows:", df.duplicated().sum())

# 3. Check unique school identifiers
id_col = next(
    col for col in df.columns
    if col.startswith("School ID (12-digit)")
)

print("\nUnique school IDs:", df[id_col].nunique())
print("Duplicate school IDs:", df[id_col].duplicated().sum())

# 4. Check identifier format
invalid_ids = ~df[id_col].fillna("").str.fullmatch(r"\d{12}")

print("Invalid school IDs:", invalid_ids.sum())
