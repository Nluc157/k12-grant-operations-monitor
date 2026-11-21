"""Validate incoming synthetic grant data; write accepted, quarantined, and alert files.

Usage:
  python src/10_quality_gatekeeper.py

Validation results are ONLY written to data/quality_demo/results; never to the
source CSVs, BigQuery, or Data Studio. Requires pandas.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
KEYS = {
    "synthetic_grants": "grant_id",
    "synthetic_expenditures": "expenditure_id",
    "synthetic_reports": "report_id",
    "synthetic_monthly_operations": "metric_id",
    "synthetic_outcomes": "outcome_id",
}
REQUIRED = {
    "synthetic_grants": ["grant_id", "school_id", "program_area", "award_amount", "start_date", "end_date", "award_date", "reporting_frequency", "target_students"],
    "synthetic_expenditures": ["expenditure_id", "grant_id", "transaction_date", "expense_category", "amount_spent"],
    "synthetic_reports": ["report_id", "grant_id", "period_start", "period_end", "due_date", "report_status", "as_of_date"],
    "synthetic_monthly_operations": ["metric_id", "grant_id", "reporting_month", "activity_status", "active_tutors", "students_served", "student_sessions_scheduled", "student_sessions_attended"],
    "synthetic_outcomes": ["outcome_id", "report_id", "metric_name", "metric_unit", "target_value", "actual_value"],
}
ALLOWED_PROGRAMS = {
    "Literacy Tutoring", "Mathematics Tutoring", "STEM Tutoring",
    "College & Career Readiness", "Specialized Academic Support",
}


def validate(input_dir: Path, output_dir: Path, school_reference: Path | None = None) -> dict:
    if input_dir.resolve() == output_dir.resolve():
        raise ValueError("Input and output directories cannot be identical")
    tables = {}
    for table, key in KEYS.items():
        path = input_dir / f"{table}.csv"
        if not path.is_file():
            raise FileNotFoundError(path)
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
        missing = set(REQUIRED[table]) - set(df.columns)
        if missing:
            raise ValueError(f"{table}: missing required columns: {sorted(missing)}")
        tables[table] = df.reset_index(drop=True)

    issues: list[dict] = []
    seen: set[tuple] = set()

    def flag(table: str, i: int, rule: str, field: str, message: str, severity: str = "ERROR") -> None:
        dedup = (table, i, rule, field)
        if dedup in seen:
            return
        seen.add(dedup)
        row = tables[table].iloc[i]
        issues.append({
            "dataset": table,
            "row_number": i + 1,
            "record_id": row.get(KEYS[table], "") or f"row-{i+1}",
            "rule_id": rule,
            "severity": severity,
            "field": field,
            "message": message,
        })

    def num(table: str, col: str, *, allow_zero=True) -> pd.Series:
        series = tables[table][col]
        result = pd.to_numeric(series, errors="coerce")
        for i, (original, value) in enumerate(zip(series, result)):
            if original.strip() == "" or pd.isna(value):
                flag(table, i, "INVALID_NUMBER", col, f"Invalid numeric value: {original!r}")
            elif value < 0 or (not allow_zero and value == 0):
                rule = "NONPOSITIVE_AWARD" if col == "award_amount" else (
                    "NONPOSITIVE_EXPENDITURE" if col == "amount_spent" else "NEGATIVE_COUNT"
                )
                flag(table, i, rule, col, f"Value outside allowed range: {original}")
        return result

    def dt(table: str, col: str, *, optional=False) -> pd.Series:
        values = tables[table][col]
        if optional and col not in tables[table].columns:
            return pd.Series(pd.NaT, index=values.index)
        parsed = pd.to_datetime(values, format="%Y-%m-%d", errors="coerce")
        for i, (raw, value) in enumerate(zip(values, parsed)):
            if pd.isna(value) and (not optional or raw.strip() != ""):
                flag(table, i, "INVALID_DATE", col, f"Invalid ISO date: {raw!r}")
        return parsed

    # Schema checks + individual record checks.
    for table, df in tables.items():
        key = KEYS[table]
        for col in REQUIRED[table]:
            for i in df.index[df[col].str.strip().eq("")]:
                flag(table, int(i), "REQUIRED_VALUE", col, "Required field is blank")
        ids = df[key].str.strip()
        for i in df.index[ids.ne("") & ids.duplicated(keep=False)]:
            flag(table, int(i), "DUPLICATE_ID", key, "Duplicate primary identifier")

    grants = tables["synthetic_grants"]
    expense = tables["synthetic_expenditures"]
    reports = tables["synthetic_reports"]
    ops = tables["synthetic_monthly_operations"]
    outcomes = tables["synthetic_outcomes"]
    for i in grants.index:
        if grants.at[i, "program_area"] not in ALLOWED_PROGRAMS:
            flag("synthetic_grants", int(i), "INVALID_CATEGORY", "program_area", "Unknown tutoring program")
        school = grants.at[i, "school_id"]
        if school and (not school.isdigit() or len(school) != 12):
            flag("synthetic_grants", int(i), "INVALID_SCHOOL_ID", "school_id", "Must be 12 digits")
    if school_reference and school_reference.is_file():
        schools = pd.read_csv(school_reference, dtype={"school_id": str}, usecols=["school_id"])
        valid_school_ids = set(schools["school_id"].dropna())
        for i in grants.index:
            school = grants.at[i, "school_id"]
            if school and school not in valid_school_ids:
                flag("synthetic_grants", int(i), "UNKNOWN_SCHOOL", "school_id", "No matching NCES reference school")

    awards = num("synthetic_grants", "award_amount", allow_zero=False)
    num("synthetic_grants", "target_students", allow_zero=False)
    gstart = dt("synthetic_grants", "start_date")
    gend = dt("synthetic_grants", "end_date")
    gaward = dt("synthetic_grants", "award_date")
    for i in grants.index:
        if pd.notna(gstart[i]) and pd.notna(gend[i]) and gstart[i] > gend[i]:
            flag("synthetic_grants", int(i), "INVALID_GRANT_PERIOD", "start_date", "Grant start after end")
        if pd.notna(gaward[i]) and pd.notna(gstart[i]) and gaward[i] > gstart[i]:
            flag("synthetic_grants", int(i), "AWARDED_AFTER_START", "award_date", "Award date after grant start")
    dates_by_grant = {
        str(gid): (gstart[i], gend[i]) for i, gid in enumerate(grants["grant_id"])
        if gid.strip() and grants["grant_id"].eq(gid).sum() == 1
    }
    awards_by_grant = {str(gid): awards[i] for i, gid in enumerate(grants["grant_id"])
                       if gid.strip() and grants["grant_id"].eq(gid).sum() == 1}
    valid_grant_ids = set(grants["grant_id"].loc[grants["grant_id"].ne("")])

    def fk_check(table: str, field: str, valid: set[str], rule: str) -> None:
        for i, foreign_id in enumerate(tables[table][field]):
            if foreign_id and foreign_id not in valid:
                flag(table, i, rule, field, f"No matching parent: {foreign_id}")

    for table in ("synthetic_expenditures", "synthetic_reports", "synthetic_monthly_operations"):
        fk_check(table, "grant_id", valid_grant_ids, "UNKNOWN_GRANT")

    money = num("synthetic_expenditures", "amount_spent", allow_zero=False)
    xdates = dt("synthetic_expenditures", "transaction_date")
    for i, row in expense.iterrows():
        bounds = dates_by_grant.get(row["grant_id"])
        if bounds and all(pd.notna(d) for d in bounds) and pd.notna(xdates[i]):
            if not (bounds[0] <= xdates[i] <= bounds[1]):
                flag("synthetic_expenditures", int(i), "EXPENSE_OUTSIDE_GRANT_PERIOD", "transaction_date", "Expenditure outside grant start/end")

    pstart = dt("synthetic_reports", "period_start")
    pend = dt("synthetic_reports", "period_end")
    due = dt("synthetic_reports", "due_date")
    submitted = dt("synthetic_reports", "submission_date", optional=True)
    snapshot = dt("synthetic_reports", "as_of_date")
    for i, row in reports.iterrows():
        if pd.notna(due[i]) and pd.notna(pend[i]) and due[i] < pend[i]:
            flag("synthetic_reports", int(i), "DUE_BEFORE_PERIOD_END", "due_date", "Due date precedes reporting period end")
        if pd.notna(pstart[i]) and pd.notna(pend[i]) and pstart[i] > pend[i]:
            flag("synthetic_reports", int(i), "INVALID_REPORT_PERIOD", "period_start", "Report starts after period ends")
        status = row["report_status"]
        if status not in {"On Time", "Late", "Overdue"}:
            flag("synthetic_reports", int(i), "INVALID_CATEGORY", "report_status", f"Unknown reporting status: {status}")
        elif (status == "On Time" and (pd.isna(submitted[i]) or (pd.notna(due[i]) and submitted[i] > due[i]))) or (
            status == "Late" and (pd.isna(submitted[i]) or (pd.notna(due[i]) and submitted[i] <= due[i]))
        ) or (status == "Overdue" and (pd.notna(submitted[i]) or (pd.notna(due[i]) and pd.notna(snapshot[i]) and snapshot[i] <= due[i]))):
            flag("synthetic_reports", int(i), "REPORT_STATUS_INCONSISTENT", "report_status", "Status conflicts with submission, deadline or snapshot")
    valid_report_ids = set(reports["report_id"].loc[reports["report_id"].ne("")])
    fk_check("synthetic_outcomes", "report_id", valid_report_ids, "UNKNOWN_REPORT")

    scheduled = num("synthetic_monthly_operations", "student_sessions_scheduled")
    attended = num("synthetic_monthly_operations", "student_sessions_attended")
    num("synthetic_monthly_operations", "active_tutors")
    num("synthetic_monthly_operations", "students_served")
    dt("synthetic_monthly_operations", "reporting_month")
    pair = ops["grant_id"].astype(str) + "|" + ops["reporting_month"].astype(str)
    for i in ops.index[pair.duplicated(keep=False)]:
        flag("synthetic_monthly_operations", int(i), "DUPLICATE_GRANT_MONTH", "reporting_month", "Multiple records for grant-month")
    for i in ops.index:
        if pd.notna(scheduled[i]) and pd.notna(attended[i]) and attended[i] > scheduled[i]:
            flag("synthetic_monthly_operations", int(i), "ATTENDANCE_EXCEEDS_SCHEDULED", "student_sessions_attended", "Attended sessions exceed scheduled")

    target = num("synthetic_outcomes", "target_value")
    actual = num("synthetic_outcomes", "actual_value")
    for i, row in outcomes.iterrows():
        name = row["metric_name"]
        if name not in {"attendance_rate", "assessment_growth_points"}:
            flag("synthetic_outcomes", int(i), "INVALID_CATEGORY", "metric_name", "Unknown outcome metric")
        if name == "attendance_rate" and (
            (pd.notna(actual[i]) and not 0 <= actual[i] <= 1) or
            (pd.notna(target[i]) and not 0 <= target[i] <= 1)
        ):
            flag("synthetic_outcomes", int(i), "INVALID_RATE", "actual_value", "Attendance ratio outside [0,1]")

    # VALID operational alerts: threshold breaches are not data-entry errors.
    blocked_expense = {x["row_number"] for x in issues if x["severity"] == "ERROR" and x["dataset"] == "synthetic_expenditures"}
    good_exp = expense.loc[~(expense.index + 1).isin(blocked_expense)].copy()
    good_exp["numeric_spending"] = pd.to_numeric(good_exp["amount_spent"], errors="coerce")
    totals = good_exp.groupby("grant_id")["numeric_spending"].sum()
    for grant_id, spent in totals.items():
        award = awards_by_grant.get(grant_id)
        if pd.notna(award) and spent > award:
            # Alert tied to the largest valid expenditure for this grant.
            matching = good_exp[good_exp["grant_id"] == grant_id]
            idx = int(matching["numeric_spending"].idxmax())
            flag("synthetic_expenditures", idx, "GRANT_OVERSPEND", "amount_spent", f"Grant {grant_id}: accepted spending {spent:.2f} exceeds award {award:.2f}", severity="WARNING")

    output_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(issues, columns=["dataset", "row_number", "record_id", "rule_id", "severity", "field", "message"]).sort_values(
        ["dataset", "row_number", "rule_id"]
    ).to_csv(output_dir / "quality_issues.csv", index=False)
    pd.DataFrame([x for x in issues if x["severity"] == "WARNING"], columns=["dataset", "row_number", "record_id", "rule_id", "severity", "field", "message"]).to_csv(
        output_dir / "operational_alerts.csv", index=False)

    table_summary = {}
    for table, df in tables.items():
        bad = {x["row_number"] for x in issues if x["dataset"] == table and x["severity"] == "ERROR"}
        mask = (df.index + 1).isin(bad)
        df.loc[~mask].to_csv(output_dir / f"{table}_accepted.csv", index=False)
        df.loc[mask].to_csv(output_dir / f"{table}_quarantined.csv", index=False)
        table_summary[table] = {"input_rows": len(df), "accepted_rows": int((~mask).sum()), "quarantined_rows": int(mask.sum())}
    summary = {
        "datasets": table_summary,
        "error_issue_count": sum(x["severity"] == "ERROR" for x in issues),
        "warning_count": sum(x["severity"] == "WARNING" for x in issues),
        "issues_by_rule": dict(sorted(Counter(x["rule_id"] for x in issues).items())),
        "policy": "ERROR quarantines a record; WARNING is retained for operational review. No automatic fixes or source modifications.",
    }
    (output_dir / "quality_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    return {"summary": summary, "issues": issues}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=ROOT / "data/quality_demo/incoming")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data/quality_demo/results")
    parser.add_argument("--school-reference", type=Path, default=ROOT / "data/processed/nces_az_schools_clean.csv")
    args = parser.parse_args()
    validate(args.input_dir, args.output_dir, args.school_reference)


if __name__ == "__main__":
    main()
