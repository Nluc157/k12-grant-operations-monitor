"""Create deterministic, intentionally flawed COPIES of synthetic K-12 source data.

Usage:
  python src/09_inject_quality_errors.py

Never edits data/synthetic. Run from anywhere; paths resolve from the repo root.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES = (
    "synthetic_grants", "synthetic_expenditures", "synthetic_reports",
    "synthetic_monthly_operations", "synthetic_outcomes",
)


def create_corrupted_copies(input_dir: Path, output_dir: Path, manifest: Path) -> pd.DataFrame:
    if input_dir.resolve() == output_dir.resolve():
        raise ValueError("Output directory must differ from the source directory")
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    frames: dict[str, pd.DataFrame] = {}
    for table in TABLES:
        p = input_dir / f"{table}.csv"
        if not p.is_file():
            raise FileNotFoundError(f"Missing required source: {p}")
        frames[table] = pd.read_csv(p, dtype=str, keep_default_na=False)
        if len(frames[table]) < 8:
            raise ValueError(f"Need at least 8 rows in {p} for nonoverlapping test cases")

    expected: list[dict[str, str | int]] = []

    def change(table: str, index: int, column: str, value: str, rule: str) -> None:
        frames[table].at[index, column] = value
        expected.append(dict(dataset=table, row_number=index + 1, rule_id=rule))

    def append_duplicate_pair(table: str, key: str, invented_key: str) -> None:
        df = frames[table]
        template = df.iloc[[6]].copy()
        template.loc[:, key] = invented_key
        first = len(df) + 1
        df = pd.concat([df, template, template.copy()], ignore_index=True)
        frames[table] = df
        expected.extend([
            dict(dataset=table, row_number=first, rule_id="DUPLICATE_ID"),
            dict(dataset=table, row_number=first + 1, rule_id="DUPLICATE_ID"),
        ])

    change("synthetic_grants", 1, "school_id", "", "REQUIRED_VALUE")
    change("synthetic_grants", 2, "award_amount", "-500", "NONPOSITIVE_AWARD")
    change("synthetic_grants", 3, "start_date", "2026-08-01", "INVALID_GRANT_PERIOD")
    change("synthetic_grants", 4, "program_area", "Unknown Tutoring", "INVALID_CATEGORY")
    append_duplicate_pair("synthetic_grants", "grant_id", "G-9998")

    change("synthetic_expenditures", 1, "grant_id", "G-9999", "UNKNOWN_GRANT")
    change("synthetic_expenditures", 2, "amount_spent", "-120.00", "NONPOSITIVE_EXPENDITURE")
    change("synthetic_expenditures", 3, "transaction_date", "2024-01-01", "EXPENSE_OUTSIDE_GRANT_PERIOD")
    append_duplicate_pair("synthetic_expenditures", "expenditure_id", "EXP-999998")
    # Valid but unusually large spending is an operational WARNING, not a rejected record.
    extra = frames["synthetic_expenditures"].iloc[[7]].copy()
    extra.loc[:, "expenditure_id"] = "EXP-999999"
    extra.loc[:, "grant_id"] = frames["synthetic_grants"].iloc[7]["grant_id"]
    extra.loc[:, "transaction_date"] = "2025-09-15"
    extra.loc[:, "amount_spent"] = "1000000.00"
    frames["synthetic_expenditures"] = pd.concat(
        [frames["synthetic_expenditures"], extra], ignore_index=True
    )
    expected.append(dict(dataset="synthetic_expenditures", row_number=len(frames["synthetic_expenditures"]), rule_id="GRANT_OVERSPEND"))

    change("synthetic_reports", 1, "due_date", "2025-01-01", "DUE_BEFORE_PERIOD_END")
    change("synthetic_reports", 2, "grant_id", "G-9999", "UNKNOWN_GRANT")
    change("synthetic_reports", 3, "report_status", "On Time", "REPORT_STATUS_INCONSISTENT")
    change("synthetic_reports", 4, "report_id", "", "REQUIRED_VALUE")

    change("synthetic_monthly_operations", 1, "student_sessions_attended", "999999", "ATTENDANCE_EXCEEDS_SCHEDULED")
    change("synthetic_monthly_operations", 2, "active_tutors", "-2", "NEGATIVE_COUNT")
    append_duplicate_pair("synthetic_monthly_operations", "metric_id", "MET-999998")

    change("synthetic_outcomes", 0, "actual_value", "1.25", "INVALID_RATE")
    change("synthetic_outcomes", 1, "report_id", "RPT-9999", "UNKNOWN_REPORT")
    append_duplicate_pair("synthetic_outcomes", "outcome_id", "OUT-999998")

    for table, df in frames.items():
        df.to_csv(output_dir / f"{table}.csv", index=False, quoting=csv.QUOTE_MINIMAL)
    result = pd.DataFrame(expected).sort_values(["dataset", "row_number", "rule_id"])
    result.to_csv(manifest, index=False)
    print(f"Generated {len(frames)} corrupted CSV copies in {output_dir}")
    print(f"Wrote {len(result)} expected issue markers to {manifest}")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=ROOT / "data/synthetic")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data/quality_demo/incoming")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data/quality_demo/expected_issues.csv")
    args = parser.parse_args()
    create_corrupted_copies(args.input_dir, args.output_dir, args.manifest)


if __name__ == "__main__":
    main()
