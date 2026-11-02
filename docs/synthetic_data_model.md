# Synthetic Grant Operations Data Model

**Project:** K–12 Grant Operations Monitor  
**Specification version:** 1.3 — grant, expenditure, and compliance-report generators implemented; finalized CSV schemas and validation results documented  
**Data classification:** SIMULATED grant, financial, reporting, staffing, and outcome data; real NCES school-reference data only

## 1. Purpose and scope

Simulate a small education nonprofit's school-level tutoring grant portfolio. The dataset supports award tracking, expenditure reconciliation, report compliance, monthly operations, student participation, and data-quality monitoring. All awards and activities are fictional; a connection to a real NCES school **does not mean that school received a grant, spent these funds, employed these tutors, or achieved these outcomes**.

**Portfolio configuration (v1):**

| Parameter | Decision |
|---|---|
| Real reference source | Arizona NCES CCD ElSi public schools, **2024–25** (`nces_az_schools`; 2,577 rows) |
| Eligible pool | Open, regular schools with reported enrollment **at least 100**; includes district and charter schools |
| Sample | 200 distinct eligible schools, selected reproducibly; **not a representative sample** |
| Awards | 250 fictional school-level grants: 150 schools receive one grant and 50 receive two different-program grants |
| Funding year | **FY2026: July 1, 2025–June 30, 2026** (all 250 grants initially share this period) |
| Monthly records | 12 per grant, July 2025–June 2026: **3,000 records** |
| Compliance CSV snapshot date | **November 1, 2026** (fixed `as_of_date` in all 775 rows); earlier/later snapshots require recalculating time-dependent compliance fields |
| Random seeds | `42` for pandas NCES school sampling; NumPy seeds `2026` for grants, `2027` for expenditures, and `2028` for compliance submissions. Each generator is deterministic for unchanged inputs and code. |
| Financial precision | Grant awards are whole-dollar integers in $1,000 increments. Expenditures use integer cents internally and two-decimal CSV values, with round-trip precision checks; BigQuery `NUMERIC` for money. |
| Source-of-truth principle | Grant amounts live in grants; transaction spending lives in expenditures; attendance counts live in monthly operations; metrics are computed, not independently randomized twice |

**Important time comparison:** NCES enrollment is from 2024–25, while simulated grant activity occurs in 2025–26. The older enrollment figure is only a modeling input, **not** an actual FY2026 school enrollment or grant-program participation count.

## 2. Table inventory and grain

| Table | Type | Grain (one row = ...) | Key | Expected records |
|---|---|---|---|---:|
| `nces_az_schools` | Real reference, existing | One NCES school | `school_id` | 2,577 |
| `synthetic_grants` | Simulated source, generated | One grant awarded to one school | `grant_id` | **250** |
| `synthetic_expenditures` | Simulated source, generated | One expense transaction charged to one grant | `expenditure_id` | **3,238** |
| `synthetic_reports` | Simulated source, generated | One required report for one grant and reporting period | `report_id` | **775** |
| `synthetic_outcomes` | Simulated source | One reported outcome metric on one submitted report | `outcome_id` | ~1,200–1,500 |
| `synthetic_monthly_operations` | Simulated source | One grant in one calendar month | `metric_id`; also unique (`grant_id`, `reporting_month`) | 3,000 |
| `vw_grant_monthly_ledger` | BigQuery **derived view**, not input CSV | One grant in one calendar month with reconciled spending and KPIs | (`grant_id`, `reporting_month`) | 3,000 |

**Relationship diagram:**

```text
nces_az_schools (school_id PK)
  1 ────< many synthetic_grants (grant_id PK, school_id FK)
                     ├── 1 ────< many synthetic_expenditures (expenditure_id PK, grant_id FK)
                     ├── 1 ────< many synthetic_reports (report_id PK, grant_id FK)
                     │                         └── 1 ────< many synthetic_outcomes (outcome_id PK, report_id FK)
                     └── 1 ────< 12 synthetic_monthly_operations (metric_id PK, grant_id FK)
```

**No direct relationship is assumed between a monthly operations row and a report row.** Outcome metrics are connected through `report_id` and report-period dates. The grant is the common parent. Do not join multiple one-to-many child tables directly on `grant_id` without aggregating them first; this causes row multiplication and overstated sums.

## 3. Column schemas

BigQuery types below describe the destination tables. Dates are ISO `YYYY-MM-DD` in CSV; `reporting_month` is the **first day** of its month, not a `YYYY-MM` string. IDs are always strings.

### 3.1 `synthetic_grants`

| Column | BigQuery type | Required | Definition / allowed values |
|---|---|---|---|
| `grant_id` | STRING | Yes | Unique ID, `G-0001` through `G-0250`; PK |
| `school_id` | STRING | Yes | Exact **12-digit** NCES ID; FK to `nces_az_schools.school_id` |
| `program_area` | STRING | Yes | `Literacy Tutoring`, `Mathematics Tutoring`, `STEM Tutoring`, `College & Career Readiness`, `Specialized Academic Support`; grade eligibility applies (see below) |
| `award_amount` | NUMERIC | Yes | Authorized award, **$75,000–$250,000**, positive; current generator writes whole-dollar integers in **$1,000 increments**; load into BigQuery `NUMERIC` |
| `award_date` | DATE | Yes | Fictional award date between April 1 and June 30, 2025 |
| `start_date` | DATE | Yes | `2025-07-01` |
| `end_date` | DATE | Yes | `2026-06-30` |
| `reporting_frequency` | STRING | Yes | `quarterly`, `semiannual`, or `annual` |
| `target_students` | INT64 | Yes | Planned distinct students to serve during the funding year; positive and <= NCES school enrollment |

**Modeling rules:** Only eligible school IDs may be assigned. Use 150 single-grant and 50 double-grant schools; two grants to a school must have different `program_area` values. Derive `target_students` from approximately 8%–25% of the reference enrollment, capped at 150, with a minimum of 20 (eligible schools have at least 100 students). Targets across multiple grants at the same school **must not be interpreted as unduplicated students**.

**Program-to-grade eligibility (introduced in v1.1, implemented in v1.2):** `College & Career Readiness` can be assigned **only if the linked NCES school's `highest_grade` is one of `9th Grade`, `10th Grade`, `11th Grade`, or `12th Grade`**. These are the exact category strings in the cleaned NCES file. Schools ending at eighth grade or below are not eligible for this program. The other four program areas are currently eligible for any selected school. For a school with two awards, choose two different categories from its allowed set. This is a **synthetic portfolio policy**, not a statement about which grades actual nonprofits may serve. The resulting program counts are random and **not required to be equal**. A more balanced, program-stratified allocation may be a future extension.

**Version 1.2 initial export validation:** The corrected generator first filters out `College & Career Readiness` when a recipient school does not offer grade 9–12, *then* randomly selects the program and generates the program-specific award. The current reproducible output has **250 grants** for **200 schools**, including **13 College & Career Readiness grants**, all meeting the grade rule; total authorized fictional funding is **$36,712,000**. Because the program-selection candidate pools changed, program assignments and dependent award amounts can differ from the pre-correction draft; school IDs, grant IDs, reporting dates/frequencies and target-student values remain unchanged. These counts reflect this particular seed and input file, not mandatory targets for future versions.

**Program-specific award bounds (whole-dollar awards, $1,000 increments):**

| Program area | Minimum award | Maximum award |
|---|---:|---:|
| Literacy Tutoring | $75,000 | $180,000 |
| Mathematics Tutoring | $75,000 | $180,000 |
| STEM Tutoring | $100,000 | $250,000 |
| College & Career Readiness | $90,000 | $220,000 |
| Specialized Academic Support | $100,000 | $230,000 |

For the grants source table, validate these per-program bounds and the $1,000 increment rule. Grant amounts are *awarded dollars*, not expenditures or cash disbursements. Zero decimal places in the present CSV do not imply that downstream expenditures must also be whole-dollar values.

### 3.2 `synthetic_expenditures`

| Column | BigQuery type | Required | Definition / allowed values |
|---|---|---|---|
| `expenditure_id` | STRING | Yes | Unique transaction ID, e.g. `EXP-000001`; PK |
| `grant_id` | STRING | Yes | FK to `synthetic_grants.grant_id` |
| `transaction_date` | DATE | Yes | Actual fictional transaction date, within the grant's funding year |
| `expense_category` | STRING | Yes | `Tutor Personnel`, `Contracted Services`, `Materials`, `Technology`, `Training`, `Administration` |
| `amount_spent` | NUMERIC | Yes | Positive expenditure amount, 2 decimal places |

**Implemented generator:** `src/05_generate_synthetic_expenditures.py` uses NumPy seed `2027` and generates **3,238 transactions** (10–16 per grant), with weighted expense categories and seasonal monthly allocation. Each grant's simulated spending is targeted at **65%–95% of its award**; validated cumulative spending is <= the award. Actual exported portfolio expenditure total: **$29,308,723.42**, against **$36,712,000** in awards (approximately **79.8%** utilization). Monetary calculations use integer cents, and the CSV is reloaded to verify round-trip precision. Expenditures are **not** synonymous with funds disbursed; no disbursement table is modeled in v1. If refunds are added later, introduce an explicit transaction type rather than silently allowing negative expenses.

### 3.3 \`synthetic_reports\`

**Implementation status:** complete; generated by \`src/06_generate_synthetic_reports.py\` and exported to \`data/synthetic/synthetic_reports.csv\`. One row represents one required reporting obligation for one grant and period, whether or not a submission was received.

| Column | BigQuery type | Required | Definition / allowed values |
|---|---|---|---|
| \`report_id\` | STRING | Yes | Unique ID, \`RPT-0001\` through \`RPT-0775\`; PK |
| \`grant_id\` | STRING | Yes | FK to \`synthetic_grants.grant_id\` |
| \`period_start\` | DATE | Yes | First day of the required reporting period |
| \`period_end\` | DATE | Yes | Last day of the required reporting period |
| \`due_date\` | DATE | Yes | Exactly 30 calendar days after \`period_end\` |
| \`submission_date\` | DATE | No | Actual simulated submission date; NULL if never submitted |
| \`report_status\` | STRING | Yes | Computed at the snapshot: \`On Time\`, \`Late\`, \`Overdue\`, or \`Pending\` |
| \`days_late\` | INT64 | Yes | Zero for on-time/pending reports; positive elapsed days for late/overdue reports (see below) |
| \`as_of_date\` | DATE | Yes | Fixed compliance evaluation date, \`2026-11-01\` in this export |

**Reporting obligations:** Source-grant frequencies define 150 quarterly grants × 4 reports = **600**, 75 semiannual grants × 2 = **150**, and 25 annual grants × 1 = **25**, for **775 total required reports across 250 grants**. Reporting periods are consecutive, nonoverlapping, and cover **July 1, 2025–June 30, 2026** for each grant. Quarterly periods end September 30, December 31, March 31, and June 30; semiannual periods end December 31 and June 30; annual periods end June 30. Each (\`grant_id\`, \`period_start\`, \`period_end\`) combination must be unique. The CSV omits a redundant \`report_type\` column: frequency is available by joining \`grant_id\` to \`synthetic_grants.reporting_frequency\`.

**Deadline policy:** For this fictional portfolio, \`due_date = period_end + 30 calendar days\`, regardless of frequency. This is an illustrative synthetic rule, **not a universal real-world grant requirement**.

**Submission simulation:** NumPy \`np.random.default_rng(2028)\` assigns scenarios with probabilities **80% on time**, **13% late**, and **7% missing**. On-time submissions occur 1–30 days after the period end; late submissions occur 1–45 days after the deadline; missing submissions have NULL \`submission_date\`. The actual seeded output is **616 On Time (79.5%)**, **100 Late (12.9%)**, and **59 Overdue (7.6%)**. These rates are modeling assumptions, not observed statistics from real schools.

**Snapshot status logic:**

- \`On Time\`: submitted on/before \`due_date\`.
- \`Late\`: submitted after \`due_date\`.
- \`Overdue\`: no submission received and \`due_date < as_of_date\`.
- \`Pending\`: no submission received and \`due_date >= as_of_date\`.

All simulated submissions in the current export occurred by **November 1, 2026**, and every deadline passed before that date. Therefore the export contains **zero Pending** reports. The stored \`report_status\` is a **derived snapshot**, not a permanently current state. For an earlier historical snapshot, filter out submissions after the chosen \`as_of_date\` before reclassifying; otherwise look-ahead bias would incorrectly count future submissions as already received.

**Days-late calculation:** \`0\` for \`On Time\` and \`Pending\`; \`(submission_date - due_date).days\` for \`Late\`; \`(as_of_date - due_date).days\` for \`Overdue\`. In the saved snapshot, late-submitted reports average **22.9 days** (maximum **45**) and overdue reports average **204.8 days** (maximum **367**). The \`days_late\` value for an overdue report becomes stale if the analysis date changes, so recalculate it for real-time monitoring.

**Validation:** The generator checks source grant counts and IDs, 775 unique report IDs, all 250 referenced grants, expected per-grant report counts, valid period ordering, the 30-day deadline rule, submission chronology, calculated statuses and lateness ranges, and the fixed evaluation date. It exports **775 rows × 9 columns**, then reloads the CSV and confirms IDs, foreign keys, the **616/100/59** classification, **59 intentionally blank submission dates**, saved \`days_late\`, and \`as_of_date\`.

### 3.4 `synthetic_monthly_operations`

| Column | BigQuery type | Required | Definition / allowed values |
|---|---|---|---|
| `metric_id` | STRING | Yes | Unique row ID, e.g. `MET-000001`; PK |
| `grant_id` | STRING | Yes | FK to `synthetic_grants.grant_id` |
| `reporting_month` | DATE | Yes | First day of the reporting month, July 2025–June 2026 |
| `activity_status` | STRING | Yes | `active` or `no_sessions` |
| `active_tutors` | INT64 | Yes | Tutor headcount; **3–15** in active months, **0** in no-session months |
| `students_served` | INT64 | Yes | Distinct grant-program participants served **during this month**; 0 for no-session months |
| `student_sessions_scheduled` | INT64 | Yes | Count of student-session opportunities scheduled in the month |
| `student_sessions_attended` | INT64 | Yes | Count of student-session opportunities actually attended |

**Modeling rules:** Create exactly one row for every (`grant_id`, `reporting_month`) combination (250 × 12). Activity usually peaks August–November and January–May; December is reduced; June/July have zero or sharply reduced programming. When `no_sessions`, tutor and participation counts are zero. When `active`, `students_served > 0`, tutor count is 3–15, scheduled sessions > 0, and `0 <= attended <= scheduled`. Generate attendance mostly at **75%–98%** of scheduled student sessions. Compute attendance as `SAFE_DIVIDE(student_sessions_attended, student_sessions_scheduled)`; return NULL when no sessions. A monthly unique student count cannot be summed across months to calculate distinct annual students.

A tutor caseload indicator can be `students_served / active_tutors` for active months. A value above **30 students per tutor** is an **illustrative review threshold**, not a proven unsafe or legally noncompliant staffing ratio. It is an operational alert, not automatically corrupt data.

### 3.5 `synthetic_outcomes`

| Column | BigQuery type | Required | Definition / allowed values |
|---|---|---|---|
| `outcome_id` | STRING | Yes | Unique metric record, e.g. `OUT-000001`; PK |
| `report_id` | STRING | Yes | FK to `synthetic_reports.report_id` |
| `metric_name` | STRING | Yes | `attendance_rate` or `assessment_growth_points` |
| `metric_unit` | STRING | Yes | `ratio` for attendance; `points` for assessment growth |
| `target_value` | NUMERIC | Yes | Target for metric: e.g. `0.90` attendance or `8.0` assessment points |
| `actual_value` | NUMERIC | Yes | Simulated measured value; same unit and scale as target |

**Modeling rules:** Create two outcome rows for each **submitted** report, with unique (`report_id`, `metric_name`). For `attendance_rate`, derive actual from **the sums of sessions attended and scheduled across that report's period**, not an unweighted average of monthly rates. When a report period has no scheduled sessions, omit the attendance outcome or store a NULL measurement with a documented missing-data status in a future schema revision; **do not fabricate 0%**. `assessment_growth_points` is fictional simulated assessment progress (for example 0–20 points), not evidence of real causal impact. Do not generate reported outcomes for unsubmitted reports.

### 3.6 `vw_grant_monthly_ledger` (derived BigQuery view)

**Grain:** one `grant_id` + one `reporting_month`. Base rows come from `synthetic_monthly_operations`. Join to `synthetic_grants` for school and award attributes, and to **pre-aggregated** transactions grouped by (`grant_id`, `DATE_TRUNC(transaction_date, MONTH)`).

| Derived column | Definition |
|---|---|
| `school_id`, `program_area` | From parent grant |
| `award_amount` | From parent grant: **repeated for context, not additive across monthly rows** |
| `monthly_spending` | `COALESCE(SUM(amount_spent), 0)` for the grant and month |
| `cumulative_spending` | Running sum of monthly spending by grant and month |
| `remaining_budget` | `award_amount - cumulative_spending` |
| `budget_utilization_rate` | `SAFE_DIVIDE(cumulative_spending, award_amount)` |
| `attendance_rate` | `SAFE_DIVIDE(student_sessions_attended, student_sessions_scheduled)` |
| `students_per_tutor` | `SAFE_DIVIDE(students_served, active_tutors)`; NULL with no tutors |

**Aggregation guardrails:** Never `SUM(award_amount)` from this monthly view to get a portfolio award total; sum grants once from `synthetic_grants`. Never sum `cumulative_spending` across months; use the latest month for each grant, or sum base expenditure transactions. Never join raw expenditures and raw outcomes directly at the grant level and then sum amounts; aggregate each one-to-many fact to the required grain first.

## 4. Generation algorithm and reproducibility

1. Load `data/processed/nces_az_schools_clean.csv` with `school_id` as **string**. Validate schema, uniqueness, 12-digit identifiers, and 2,577 reference records.
2. Filter for `updated_status = '1-Open'`, `school_type = '1-Regular school'`, `enrollment_data_status = 'reported'`, and `total_students >= 100`; sample 200 unique school IDs using seed `42`.
3. Assign 250 grants to these schools (150 one-grant schools, 50 two-grant schools) and distinct grant IDs. Generate per-school program categories **only from that school’s allowed grade-dependent program pool**; prevent repeated program categories for a school. Use NumPy RNG seed `2026` (separate from pandas sampling seed `42`). Generate positive whole-dollar awards in $1,000 increments within the per-program ranges above; then targets, dates, and reporting frequency.
4. **Completed:** Generate expenditure transactions within funding dates using seed `2027`, seasonal distribution, and integer-cent money; validate award-level caps and CSV round-trip precision.
5. **Completed:** Generate report obligations from grant frequencies and dates; simulate on-time, late, and unsubmitted scenarios with seed `2028`; calculate status and days late as of `2026-11-01`; export and reload for validation.
6. **Planned:** Generate monthly operations for all 12 months per grant. Derive sensible staffing and student-session counts, including seasonality and no-session months.
7. **Planned:** Generate two outcome metrics per submitted report, deriving attendance from monthly session counts for the matching period.
8. Run all clean-data checks **before** writing each validated output. Keep a separate, deterministic injected-error copy for pipeline demonstrations.

All generated IDs are stable, and rerunning with identical inputs and seed should produce identical **data and row order**. Generator should not silently depend on today's date, mutable file ordering, or global random state.

## 5. Business rules and validation matrix

| Check ID | Rule | Type | Expected action |
|---|---|---|---|
| DQ-01 | Every primary key is unique and non-NULL | Structural | Reject/quarantine offending rows |
| DQ-02 | All `school_id` values are 12-digit strings and exist in real NCES data | Referential | Reject invalid grants |
| DQ-03 | All `grant_id` and `report_id` foreign keys resolve to parents | Referential | Reject orphan child rows |
| DQ-04 | Exactly 12 unique, consecutive valid monthly records per grant | Completeness | Flag missing/duplicate month |
| DQ-05 | Award and expenditure amounts are valid positive two-decimal values | Financial-data quality | Reject negative/invalid amounts |
| DQ-06 | Transaction dates fall inside the linked grant's start/end dates | Temporal | Reject invalid transactions |
| DQ-07 | Report periods align to frequency and dates; due date = period end + 30 days | Temporal | Flag/reject invalid obligations |
| DQ-08 | `submission_date` is NULL or after `period_end`; no logically impossible chronology | Temporal | Flag invalid submissions |
| DQ-09 | Student/tutor/session counts are nonnegative whole numbers; attended <= scheduled | Operational-data quality | Reject invalid measurements |
| DQ-10 | For active months: tutors > 0, served > 0, scheduled > 0; no-session months have zeros | Consistency | Flag missing/contradictory reports |
| DQ-11 | Attendance outcome equals session-weighted rate for matching report period, allowing 0.001 tolerance | Cross-table reconciliation | Flag mismatches |
| DQ-12 | Total monthly ledger spending reconciles to raw expenditure totals by grant | Cross-table reconciliation | Flag mismatch |
| DQ-13 | Every `College & Career Readiness` award belongs to a school whose NCES `highest_grade` is `9th Grade`, `10th Grade`, `11th Grade`, or `12th Grade`; program categories are unique within a school | Business eligibility | Reject/flag invalid grant assignment |
| DQ-14 | Grant awards match their program-specific bounds and are integer multiples of $1,000 | Financial business rule | Reject invalid award |
| DQ-15 | Report status and `days_late` agree with dates and `as_of_date`; no duplicate grant-period obligations | Compliance consistency | Flag incorrectly classified or duplicate reports |
| OPS-01 | Total expenditures exceed authorized award | Financial exception | Alert finance reviewer; not necessarily a malformed record |
| OPS-02 | Report is overdue as of selected snapshot | Compliance exception | Alert grants manager |
| OPS-03 | Students served per tutor > 30 in an active month | Capacity-review alert | Flag for investigation; **not** assert safety/legal violation |
| OPS-04 | Attendance rate below 75% in an active month | Performance-review alert | Flag for investigation |

**Enforcement:** BigQuery keys are **logical constraints**, not a replacement for application-level enforcement. Implement checks using Python and SQL anti-joins, uniqueness tests, totals, and reconciliation queries. Separate structural errors from legitimate but concerning operational events.

## 6. Controlled anomaly-injection plan

Generate the clean baseline first, then copy records into a **separate simulated incoming layer** and deterministically inject known issues. Never contaminate the clean baseline or the source NCES CSV.

| Anomaly ID | Injected example | Expected detection |
|---|---|---|
| A-01 | Duplicate one `expenditure_id` with a second row | DQ-01 duplicate transaction |
| A-02 | Replace one grant's `school_id` with nonexistent 12-digit ID | DQ-02 invalid NCES foreign key |
| A-03 | Set one expenditure `amount_spent` to `-100.00` | DQ-05 negative amount |
| A-04 | Set `active_tutors` to NULL for a month with scheduled sessions | DQ-09/DQ-10 missing required staffing |
| A-05 | Add a legitimate positive expenditure that puts one grant over award | OPS-01 overspending alert (do not silently delete transaction) |
| A-06 | Raise monthly participants relative to tutor count past 30 | OPS-03 operational capacity alert |

Overdue submissions are naturally generated operational exceptions; they are not automatically quarantined. Record which rows and values were altered so validation can be tested against known expected findings. The test should assert that injected anomalies are found **without** flooding the baseline with false positives.

## 7. Files, BigQuery objects, and project sequencing

**Completed generated files (clean synthetic baseline):**

\`\`\`text
data/synthetic/synthetic_grants.csv          # 250 rows; 9 columns
data/synthetic/synthetic_expenditures.csv    # 3,238 rows; 5 columns
data/synthetic/synthetic_reports.csv         # 775 rows; 9 columns
\`\`\`

**Generators:**

\`\`\`text
src/04_generate_synthetic_data.py             # Grants, pandas seed 42; NumPy seed 2026
src/05_generate_synthetic_expenditures.py     # Expenditure transactions, seed 2027
src/06_generate_synthetic_reports.py          # Reporting obligations/compliance, seed 2028
\`\`\`

**Planned files/layers:**

\`\`\`text
data/synthetic/synthetic_monthly_operations.csv
data/synthetic/synthetic_outcomes.csv

data/synthetic/incoming/                  # Separate deliberately modified/error examples
data/validation/synthetic_quality_issues.csv
data/validation/synthetic_operational_alerts.csv
\`\`\`

The current baseline CSVs live directly under \`data/synthetic/\`; any future \`clean/\` curated subfolder would be an optional explicit reorganization, **not the current export location**.

**BigQuery project/dataset:** \`my-project-7-5-391917.k12_grant_operations\` (the five synthetic source tables are planned for loading; later create \`vw_grant_monthly_ledger\` and monitoring views).

**Repository documentation:** This file specifies schemas and rules. Extend the main data dictionary or add a synthetic dictionary as remaining tables are implemented.

**Current Milestone 3 progress: 3 of 5 synthetic source datasets generated, exported, and validated** (grants, expenditures, compliance reports). Monthly operations and outcomes remain planned. This milestone is **not yet fully complete**.

**Milestone 3 acceptance criteria:**

- [ ] Five clean synthetic source tables generated reproducibly, with all specified columns and types.
- [ ] Exactly 200 selected real school IDs, 250 grants, and 3,000 unique monthly rows.
- [ ] All baseline primary/foreign-key, grade/program eligibility, date, financial, session-count, and reconciliation checks pass.
- [ ] The validated baseline is distinct from incoming injected-error files.
- [ ] Seeded anomalies are individually detected and classified as data-quality errors or operational exceptions.
- [ ] The derived monthly view has one row per grant-month and reconciles monthly spending to expenditures.
- [ ] README/dashboard clearly label grant amounts, expenditures, reports, staffing, and outcomes as **synthetic**; avoid implying findings about actual schools.

## 8. Explicit limits and future extensions

- The real NCES sample supports school identifiers and contextual attributes only. **All grant and performance records are fictional** and must never be presented as records from actual schools or nonprofits.
- Sampling only regular, open schools with sufficient reported enrollment excludes other school types; findings are not representative of all Arizona schools or charter schools.
- Program participants can appear in multiple months or grants. Monthly `students_served` and grant-level targets cannot be summed into unduplicated annual people counts.
- The ledger tracks **expenses**, not cash disbursements. A future cash-flow model would need a separate disbursement table.
- A 2025–26 single-year portfolio supports retrospective reporting; a later second cohort (FY2027) could support actively upcoming deadlines and multiyear trends as of November 2026.
- No personally identifiable student or staff data will be generated.
