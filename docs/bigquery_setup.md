# BigQuery setup and reproducibility guide

**Project:** K–12 Grant Operations Monitor  
**Classification:** synthetic grant, expenditure, compliance, tutoring and outcome records; real NCES Arizona school reference information only.  
**Analytics period:** July 1, 2025–June 30, 2026.  
**Compliance status snapshot:** **November 1, 2026** (fixed in the saved source records, not today's date).

## 1. Reproduction scope

This guide recreates the **BigQuery analytical tables and views** used by the four-page Looker Studio dashboard. It is not a claim that the dashboard or BigQuery environment has been rebuilt and executed in a second project. The three dashboard-specific view definitions were recovered from the owner's BigQuery `INFORMATION_SCHEMA.TABLES` export and saved as [`../sql/dashboard_views.sql`](../sql/dashboard_views.sql).

For the Python generation steps, see the [repository README](../README.md) and [synthetic data model](synthetic_data_model.md). The Data Quality Gatekeeper runs on separate test copies, not on the live dashboard data.

## 2. Create the BigQuery dataset

In the BigQuery console, choose or create a Google Cloud project and create a dataset named `k12_grant_operations`. Select an appropriate data location and keep it consistent for all six tables and dashboard views. The source SQL uses:

```text
my-project-7-5-391917.k12_grant_operations
```

If your project ID is different, replace **every** occurrence of `my-project-7-5-391917` in the SQL files before executing them. Required access includes the ability to create/load tables, create views, run queries, and connect Looker Studio; your cloud environment may incur usage charges.

## 3. Load the six source tables (in this order)

Create one BigQuery table for each CSV below. In the BigQuery console, choose **Create table → Upload → CSV**, check **Header rows to skip = 1**, and set an explicit schema. Use the files from the repository, not the separately corrupted Data Quality Gatekeeper copies.

| Step | Repository CSV | Destination table | Expected rows |
|---|---|---|---:|
| 1 | `data/processed/nces_az_schools_clean.csv` | `nces_az_schools` | 2,577 |
| 2 | `data/synthetic/synthetic_grants.csv` | `synthetic_grants` | 250 |
| 3 | `data/synthetic/synthetic_expenditures.csv` | `synthetic_expenditures` | 3,238 |
| 4 | `data/synthetic/synthetic_reports.csv` | `synthetic_reports` | 775 |
| 5 | `data/synthetic/synthetic_monthly_operations.csv` | `synthetic_monthly_operations` | 3,000 |
| 6 | `data/synthetic/synthetic_outcomes.csv` | `synthetic_outcomes` | 1,432 |

**Schema types:** Fields not listed as numeric/date below are `STRING`. Import identifiers such as `school_id`, `agency_id`, `grant_id`, and `report_id` as **STRING**, so leading zeros are preserved. Use **NUMERIC** for financial amounts and metric values, **INT64** for whole-number counts, **FLOAT64** for teacher FTE, and **DATE** for dates.

| Table | `NUMERIC` | `INT64` | `FLOAT64` | `DATE` |
|---|---|---|---|---|
| `nces_az_schools` | — | `total_students` | `fte_teachers` | — |
| `synthetic_grants` | `award_amount` | `target_students` | — | `award_date`, `start_date`, `end_date` |
| `synthetic_expenditures` | `amount_spent` | — | — | `transaction_date` |
| `synthetic_reports` | — | `days_late` | — | `period_start`, `period_end`, `due_date`, `submission_date`, `as_of_date` |
| `synthetic_monthly_operations` | — | `active_tutors`, `students_served`, `student_sessions_scheduled`, `student_sessions_attended` | — | `reporting_month` |
| `synthetic_outcomes` | `target_value`, `actual_value` | — | — | — |

For the exact full column lists, permissible values, and source-table relationships, use [NCES data dictionary](data_dictionary.md) and [synthetic data model](synthetic_data_model.md). Blank `submission_date` cells are **NULL**, not a date of zero. Zero session months are valid; do not calculate attendance for those rows by dividing by zero.

### Check source row counts

Run in BigQuery Standard SQL after loading the tables:

```sql
SELECT 'nces_az_schools' AS source_table, COUNT(*) AS row_count FROM `my-project-7-5-391917.k12_grant_operations.nces_az_schools`
UNION ALL SELECT 'synthetic_grants', COUNT(*) FROM `my-project-7-5-391917.k12_grant_operations.synthetic_grants`
UNION ALL SELECT 'synthetic_expenditures', COUNT(*) FROM `my-project-7-5-391917.k12_grant_operations.synthetic_expenditures`
UNION ALL SELECT 'synthetic_reports', COUNT(*) FROM `my-project-7-5-391917.k12_grant_operations.synthetic_reports`
UNION ALL SELECT 'synthetic_monthly_operations', COUNT(*) FROM `my-project-7-5-391917.k12_grant_operations.synthetic_monthly_operations`
UNION ALL SELECT 'synthetic_outcomes', COUNT(*) FROM `my-project-7-5-391917.k12_grant_operations.synthetic_outcomes`;
```

## 4. Build views in dependency order

Run the SQL statements in the following order, using **BigQuery Standard SQL**. `CREATE OR REPLACE VIEW` allows rerunning definitions without manually deleting old views. The foundational file interleaves view definitions with validation `SELECT` statements; execute the complete file as a script or run its creation statements in the order they appear.

1. Optional NCES-only view: [`../sql/08_create_open_schools_view.sql`](../sql/08_create_open_schools_view.sql) creates `vw_nces_open_schools`.
2. [`../sql/bigquery_grant_operations.sql`](../sql/bigquery_grant_operations.sql) creates these **six** foundational views, in file order:
   - `vw_grant_financials`
   - `vw_grant_compliance`
   - `vw_grant_monthly_ledger`
   - `vw_grant_outcomes`
   - `vw_report_compliance_detail`
   - `vw_grant_portfolio` (depends on financial, compliance and outcomes views)
3. [`../sql/dashboard_views.sql`](../sql/dashboard_views.sql) creates the **three recovered dashboard-specific views**:
   - `vw_grant_monthly_dashboard` (depends on monthly ledger and portfolio)
   - `vw_grant_monthly_operations_dashboard` (depends on monthly ledger and portfolio)
   - `vw_grant_operations_summary` (depends on monthly ledger, portfolio and outcomes)
4. Optional stakeholder analyses: [`../sql/stakeholder_insights.sql`](../sql/stakeholder_insights.sql). These are `SELECT` queries that reuse the views; they create no new tables or views.

The dashboard-specific DDL is the exact view logic exported from BigQuery, with only `CREATE VIEW` changed to `CREATE OR REPLACE VIEW` for repeatable setup.

## 5. Reconcile dashboard totals

The queries below are read-only. Compare the output with expected figures for this **seeded synthetic dataset**. If numbers differ, first check input CSV versions, imported types, row counts, and for joins that accidentally multiply grant-level metrics.

### Financial and compliance checks

```sql
SELECT
  COUNT(*) AS grants,
  COUNT(DISTINCT grant_id) AS distinct_grants,
  SUM(award_amount) AS funding_awarded,
  ROUND(SUM(total_spent), 2) AS expenditures,
  ROUND(SUM(remaining_funding), 2) AS funding_remaining
FROM `my-project-7-5-391917.k12_grant_operations.vw_grant_portfolio`;

SELECT
  COUNT(*) AS required_reports,
  COUNTIF(report_status = 'On Time') AS on_time_reports,
  COUNTIF(report_status = 'Late') AS late_reports,
  COUNTIF(report_status = 'Overdue') AS overdue_reports
FROM `my-project-7-5-391917.k12_grant_operations.vw_report_compliance_detail`;
```

Expected: 250 distinct grants; **$36,712,000.00** awarded; **$29,308,723.42** spent; **$7,403,276.58** remaining. Reports: **775** total; **616 on time**, **100 late**, **59 overdue**.

### Three dashboard-view checks

```sql
SELECT
  COUNT(*) AS grant_month_rows,
  COUNT(DISTINCT CONCAT(grant_id, '|', CAST(reporting_month AS STRING))) AS distinct_grant_months,
  ROUND(SUM(monthly_spending), 2) AS total_monthly_spending
FROM `my-project-7-5-391917.k12_grant_operations.vw_grant_monthly_dashboard`;

SELECT
  COUNT(*) AS grant_month_rows,
  SUM(sessions_scheduled) AS sessions_scheduled,
  SUM(sessions_attended) AS sessions_attended
FROM `my-project-7-5-391917.k12_grant_operations.vw_grant_monthly_operations_dashboard`;

SELECT
  COUNT(*) AS grant_rows,
  COUNT(DISTINCT grant_id) AS distinct_grants,
  SUM(sessions_scheduled) AS sessions_scheduled,
  SUM(sessions_attended) AS sessions_attended,
  SUM(growth_outcomes) AS eligible_growth_metrics,
  SUM(growth_targets_met) AS growth_metrics_meeting_target,
  ROUND(100 * SAFE_DIVIDE(SUM(growth_targets_met), SUM(growth_outcomes)), 2) AS growth_target_attainment_pct
FROM `my-project-7-5-391917.k12_grant_operations.vw_grant_operations_summary`;
```

Expected: **3,000 unique grant-month rows** in each monthly view; monthly spending **$29,308,723.42**; session totals **651,380 scheduled / 566,547 attended**; summary **250 unique grant rows**; **426 of 716 growth metrics** meeting target (**59.50%**).

### Check that all expected views exist

```sql
SELECT table_name
FROM `my-project-7-5-391917.k12_grant_operations.INFORMATION_SCHEMA.VIEWS`
WHERE table_name IN (
  'vw_nces_open_schools', 'vw_grant_financials', 'vw_grant_compliance',
  'vw_grant_monthly_ledger', 'vw_grant_outcomes', 'vw_report_compliance_detail',
  'vw_grant_portfolio', 'vw_grant_monthly_dashboard',
  'vw_grant_monthly_operations_dashboard', 'vw_grant_operations_summary'
)
ORDER BY table_name;
```

The optional NCES view brings the expected total to **10**; without it, **9** dashboard/operational views are sufficient for this setup. This view inventory is not a substitute for checking each chart's data source in Looker Studio.

## 6. Reconnect or validate the Looker Studio dashboard

Dashboard: [K–12 Grant Operations Monitor — Synthetic Demo](https://datastudio.google.com/u/0/reporting/bd3477ef-8372-42ef-b220-5315f5081232).

Verify all four pages with **All Counties / All Programs** filters, and then test selected county/program filters. Check that each chart's underlying view exists, field definitions still match, and figures agree with the totals above. The dashboard may contain chart-specific aggregations or data sources that are not captured by the view metadata export; review chart settings if any visualization fails or shows a partial-refresh warning.

**Aggregation rules:** Use distinct grant-level rows for grant counts and awards, monthly ledger rows for session and monthly spending sums, report-level rows for compliance, and submitted-report `assessment_growth_points` records for academic growth target attainment. Do **not** add together `award_amount` repeated across 12 monthly rows, or average percentages without weighting by their denominators.

## 7. Interpretation and publication safeguards

- **Only NCES school reference information is real.** The 200 schools linked to 250 simulated awards are a reproducible, nonrepresentative sample; grant performance and funds are imaginary.
- **Compliance aging is fixed as of November 1, 2026.** Days overdue are not calculated relative to the current date; do not describe the dataset as live.
- **Tutoring sessions are student-session opportunities**, not unique group meetings or unique students. The same student can appear in multiple periods.
- **Growth attainment** is `426 / 716 = 59.5%` of submitted-report outcome metrics meeting a fictional **8-point growth target**, not a percent of students improving or evidence of causal program effectiveness.
- **Program comparisons** are descriptive for this model. Assessment-growth values are simulated using attendance, reporting period, and noise; they are not validated against actual assessments.
- A successful BigQuery query and a valid dashboard do not prove data accessibility to public readers. Confirm shared report permissions separately before publishing a portfolio link.

## 8. Reproducibility sign-off checklist

- [ ] Six source CSV tables imported with correct schemas and row counts.
- [ ] Six foundational analytical views run successfully.
- [ ] Three dashboard-specific views run successfully.
- [ ] Optional NCES-only view recreated, if used.
- [ ] Financial, compliance, tutoring, and growth totals match expected values.
- [ ] Four Looker Studio pages load with filters and show expected totals.
- [ ] README documentation links resolve; synthetic-data disclaimer remains prominent.
- [ ] No secrets, service-account credentials or private student-level records are committed or shared.
