# Automated Data Quality Gatekeeper — Milestone 5

## What this demo establishes

This is a **synthetic data-quality demonstration** for an education grant operations portfolio. It does not identify errors at real Arizona schools. Original NCES reference data, clean synthetic source data, BigQuery views, and the Data Studio dashboard remain untouched.

## Inputs and scope

The gatekeeper reads the project's five existing source CSVs in `data/synthetic/`:

- `synthetic_grants.csv`: unique grants, 12-digit school IDs, program names, award amounts, grant and award dates.
- `synthetic_expenditures.csv`: unique transactions, valid grant references, positive amounts, within grant dates.
- `synthetic_reports.csv`: unique obligations, parent grants, deadline versus period end, and status/submission consistency.
- `synthetic_monthly_operations.csv`: unique monthly metric IDs, no duplicate grant-month, nonnegative counts, attended no more than scheduled.
- `synthetic_outcomes.csv`: unique outcomes, valid reporting references, allowable metric names and attendance ratios.

If `data/processed/nces_az_schools_clean.csv` exists, school IDs are checked against that reference file. The NCES file is not altered.

## Run from repository root

```bash
python -m pip install pandas pytest
python src/09_inject_quality_errors.py
python src/10_quality_gatekeeper.py
python src/11_verify_quality_detection.py
python -m pytest -q
```

You may supply `--input-dir` / `--output-dir` to either script. Use `--help` for options. The injector also writes `data/quality_demo/expected_issues.csv`, an explicit manifest used for evaluating detection.

## Outputs

- `data/quality_demo/incoming/*.csv` — reproducibly corrupted copies, NEVER the clean source CSVs.
- `data/quality_demo/expected_issues.csv` — injection manifest, for checking detection quality; **not used by the validator**.
- `data/quality_demo/results/quality_issues.csv` — per-row issues with severity, rule ID, field, and record ID.
- `data/quality_demo/results/operational_alerts.csv` — valid but concerning business events.
- `data/quality_demo/results/quality_summary.json` — record and rule counts.
- `data/quality_demo/results/injection_detection_summary.json` — compares injected known defects with independent quality checks, reporting the fraction detected.
- `data/quality_demo/results/*_accepted.csv` — records without ERROR severity issues.
- `data/quality_demo/results/*_quarantined.csv` — records containing one or more ERROR severity issues.

Rows are identified by their 1-based data-row position in the **incoming** CSV. The validator does not use the injector manifest. Issue counts can exceed quarantined rows when one row triggers multiple rules.

## Decision policy

**ERROR:** Reject/quarantine affected records, and leave source values unchanged. Duplicate IDs, invalid amounts, unknown foreign keys, invalid dates, and inconsistent reporting statuses fall here.

**WARNING:** Keep records in accepted output, but flag for human investigation. A grant's aggregate accepted expenditures above its award is a financial oversight alert, not necessarily a data-entry error. It is never silently dropped or auto-corrected.

**No silent fixing.** All suggested corrections require a separate review/approval workflow. Accepted output is a demonstration artifact and is **not loaded automatically** into the production/synthetic dashboard.

## Interpretation and limitations

- Rules are deliberately limited to high-value checks; this is not a comprehensive production data contract.
- Referential checks inspect the submitted raw parent-key sets. A future enhancement should cascade quarantine to children of invalid parents and separately quantify those impacts.
- Spending alerts use accepted expenditure rows and the corresponding submitted grant award. If award records are invalid or ambiguous, alerts require review.
- There is no student-level data in the five sources. Academic growth outcomes are *reported metric records*, not counts of individual students.
- Fixed reporting snapshot dates must not be presented as current live compliance results.
- Run against full project files to obtain actual detection and quarantine counts; the included tests use small synthetic fixtures.
