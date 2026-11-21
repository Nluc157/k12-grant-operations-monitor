"""Fast, self-contained regression tests: no BigQuery account required."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def load_script(name):
    spec = importlib.util.spec_from_file_location(name.replace(".", "_"), ROOT / "src" / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


injector = load_script("09_inject_quality_errors.py")
gatekeeper = load_script("10_quality_gatekeeper.py")


def sample_data(folder: Path) -> None:
    folder.mkdir(parents=True)
    grants, expenses, reports, monthly, outcomes = [], [], [], [], []
    for n in range(1, 11):
        grant_id = f"G-{n:04d}"
        report_id = f"RPT-{n:04d}"
        grants.append(dict(grant_id=grant_id, school_id=f"04000000{n:04d}",
                           program_area="Mathematics Tutoring", award_amount="10000",
                           award_date="2025-06-01", start_date="2025-07-01",
                           end_date="2026-06-30", reporting_frequency="annual",
                           target_students="100"))
        expenses.append(dict(expenditure_id=f"EXP-{n:06d}", grant_id=grant_id,
                             transaction_date="2025-09-15", expense_category="Tutor Personnel",
                             amount_spent="100.00"))
        reports.append(dict(report_id=report_id, grant_id=grant_id, period_start="2025-07-01",
                            period_end="2025-09-30", due_date="2025-10-30",
                            submission_date="2025-10-10" if n != 4 else "",
                            report_status="On Time" if n != 4 else "Overdue",
                            days_late="0" if n != 4 else "2", as_of_date="2025-11-01"))
        monthly.append(dict(metric_id=f"MET-{n:06d}", grant_id=grant_id,
                            reporting_month="2025-09-01", activity_status="active",
                            active_tutors="3", students_served="20",
                            student_sessions_scheduled="100", student_sessions_attended="85"))
        outcomes.append(dict(outcome_id=f"OUT-{n:06d}", report_id=report_id,
                             metric_name="attendance_rate" if n % 2 else "assessment_growth_points",
                             metric_unit="ratio" if n % 2 else "points",
                             target_value="0.90" if n % 2 else "8.0",
                             actual_value="0.85" if n % 2 else "9.0"))
    for name, records in [
        ("synthetic_grants", grants), ("synthetic_expenditures", expenses),
        ("synthetic_reports", reports), ("synthetic_monthly_operations", monthly),
        ("synthetic_outcomes", outcomes),
    ]:
        pd.DataFrame(records).to_csv(folder / f"{name}.csv", index=False)


def test_clean_baseline_is_accepted(tmp_path):
    source = tmp_path / "clean"
    sample_data(source)
    result = gatekeeper.validate(source, tmp_path / "clean_results")
    assert result["summary"]["error_issue_count"] == 0
    assert result["summary"]["warning_count"] == 0
    assert all(x["quarantined_rows"] == 0 for x in result["summary"]["datasets"].values())


def test_injected_defects_are_caught_and_alerts_remain_accepted(tmp_path):
    source, dirty, manifest = tmp_path / "clean", tmp_path / "incoming", tmp_path / "expected.csv"
    sample_data(source)
    expected = injector.create_corrupted_copies(source, dirty, manifest)
    result = gatekeeper.validate(dirty, tmp_path / "results")
    caught = {(x["dataset"], x["row_number"], x["rule_id"]) for x in result["issues"]}
    expected_set = set(expected[["dataset", "row_number", "rule_id"]].itertuples(index=False, name=None))
    assert expected_set <= caught, f"Missed injected issues: {expected_set - caught}"
    assert result["summary"]["warning_count"] >= 1
    assert "GRANT_OVERSPEND" in result["summary"]["issues_by_rule"]
    accepted = pd.read_csv(tmp_path / "results" / "synthetic_expenditures_accepted.csv")
    assert "EXP-999999" in accepted["expenditure_id"].values
    assert (tmp_path / "results" / "quality_issues.csv").exists()
    assert (tmp_path / "results" / "quality_summary.json").exists()


def test_never_overwrite_original_input(tmp_path):
    source = tmp_path / "clean"
    sample_data(source)
    files_before = {p.name: p.read_bytes() for p in source.glob("*.csv")}
    injector.create_corrupted_copies(source, tmp_path / "incoming", tmp_path / "expected.csv")
    gatekeeper.validate(tmp_path / "incoming", tmp_path / "results")
    assert files_before == {p.name: p.read_bytes() for p in source.glob("*.csv")}


def test_manifest_recall_audit(tmp_path):
    verifier = load_script("11_verify_quality_detection.py")
    source = tmp_path / "clean"
    sample_data(source)
    injector.create_corrupted_copies(source, tmp_path / "incoming", tmp_path / "expected.csv")
    gatekeeper.validate(tmp_path / "incoming", tmp_path / "results")
    result = verifier.verify(tmp_path / "expected.csv", tmp_path / "results" / "quality_issues.csv")
    assert result["injection_detection_rate_pct"] == 100.0
    assert not result["missed"]
