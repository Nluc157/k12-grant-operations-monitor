# K-12 Grant Performance & Program Outcomes

## Stakeholder report | Synthetic FY 2025-26 demonstration

**Audience:** Hypothetical director of education programs or grant operations manager  
**Dashboard filters:** All Counties / All Programs  
**Dashboard review date:** December 17, 2026  
**Important disclosure:** School reference details originate from real Arizona NCES records, but every grant, award, expenditure, obligation, tutoring activity, and academic outcome is **synthetic**. A real school appearing in this exercise does not imply actual participation, funding, noncompliance, or performance.

## Executive summary

The fictional portfolio contains **250 grants** assigned to **200 school IDs** and represents **$36.71 million** in awards. It recorded **$29.31 million** in expenditures, leaving **$7.40 million** (79.8% of the total awarded amount spent). There are **59 overdue reporting obligations** affecting **54 grants**; in total 616 of 775 required reports were on time (79.5%).

Tutoring operations recorded 651,380 scheduled student-session opportunities and 566,547 attended (87.0%). **Growth target attainment was 426/716 = 59.5%**: the fraction of eligible *submitted-report academic growth metrics* whose modeled actual value met the illustrative 8-point target. It is **not** a student improvement rate.

Three priorities are recommended: (1) triage repeat overdue obligations using an accountable follow-up queue, (2) review remaining award balances and compare county overdue *rates* rather than counts alone, and (3) evaluate tutoring participation alongside academic target attainment without confusing association with causation.

## 1. Financial overview

| Indicator | Result | Interpretation |
|---|---:|---|
| Funding awarded | $36.71M | Sum of fictional authorized awards, one per grant |
| Expenditures | $29.31M | Sum of modeled expenditure transactions |
| Funding remaining | $7.40M | Awarded minus expended; not synonymous with unobligated cash |
| Funding utilization | 79.8% | Total expenditure / total awards |

The dashboard suggests the largest allocations to STEM Tutoring and Specialized Academic Support and the smallest to College & Career Readiness. Monthly spending is variable, with a December dip and January recovery. **Recommended action:** reconcile major unspent balances against approved budgets, obligations, spend deadlines, and fiscal-period completeness before deciding that underspending is problematic.

## 2. Compliance monitoring and priority follow-up

| Reporting status | Obligations | Share |
|---|---:|---:|
| On time | 616 | 79.5% |
| Late | 100 | 12.9% |
| Overdue | 59 | 7.6% |
| **Total** | **775** | **100%** |

The 59 overdue obligations affect **54 distinct grants (21.6% of grants)**. Maricopa (32) and Pima (13) together represent **45 of 59 overdue reports (76.3%)**. Raw county counts should be normalized for the number of reporting obligations.

### SQL-driven insight: overdue risk by county

| County | Required reports | Overdue reports | Overdue / required |
|---|---:|---:|---:|
| Maricopa | 448 | 32 | 7.1% |
| Pima | 106 | 13 | 12.3% |
| Pinal | 65 | 4 | 6.2% |
| Yavapai | 20 | 3 | 15.0% |
| Yuma | 24 | 3 | 12.5% |

Pima has a higher overdue share (12.3%) than Maricopa (7.1%), despite fewer overdue reports in absolute terms. Yavapai's 15.0% uses a small denominator of only 20 obligations, so it should not be characterized as systematically higher-risk. **Management action:** conduct a targeted process review in Pima, compare procedures and reporting frequency, and flag small-sample uncertainty.

### SQL-driven insight: five-grant repeat-overdue queue

| Synthetic grant | Program area | County | Overdue reports | Funding remaining |
|---|---|---|---:|---:|
| G-0026 | STEM Tutoring | Maricopa | 2 | $34,830 |
| G-0071 | Literacy Tutoring | Pinal | 2 | $22,598 |
| G-0044 | STEM Tutoring | Maricopa | 2 | $21,860 |
| G-0069 | Literacy Tutoring | Pima | 2 | $18,935 |
| G-0160 | Mathematics Tutoring | Maricopa | 2 | $16,711 |

These five grants account for **10 of the 59 overdue reports (16.9%)** and approximately **$114,934 in remaining award balances**. The prioritization sorts by overdue report count, then remaining award balance; it is an illustrative triage rule, not a validated risk model. **Management action:** assign case owners to these grants first, verify the reporting history, and reconcile contract obligations with remaining balances. A remaining balance is *not* evidence of improper spending.

**Time convention:** The stored compliance status and aging are evaluated **as of November 1, 2026**. For example, 367 days past an October 30, 2025 deadline is consistent with that fixed reporting snapshot, not the December 17, 2026 dashboard viewing date. These are all synthetic reporting records.

## 3. Tutoring delivery and outcomes

| Indicator | Result | Measurement level |
|---|---:|---|
| Student-session opportunities scheduled | 651,380 | Sum over grant-month records |
| Student-session opportunities attended | 566,547 | Sum over grant-month records |
| Difference, scheduled minus attended | 84,833 | Not necessarily 84,833 no-shows; cancellations and scheduling require examination |
| Portfolio attendance rate | 87.0% | Total attended / total scheduled |
| Growth target attainment | 59.5% | 426 eligible report-level growth outcomes meeting target / 716 eligible outcomes |

### SQL-driven insight: attendance vs. growth by program

| Program area | Portfolio session attendance | Growth target attainment | Growth target metrics met / eligible |
|---|---:|---:|---:|
| Literacy Tutoring | 87.3% | 68.0% | 117 / 172 |
| STEM Tutoring | 86.5% | 62.9% | 95 / 151 |
| Specialized Academic Support | 87.2% | 57.7% | 101 / 175 |
| Mathematics Tutoring | 87.0% | 53.0% | 96 / 181 |
| College & Career Readiness | 86.5% | 45.9% | 17 / 37 |

**Interpretation:** Program attendance rates span only about **0.8 percentage points**, whereas growth target attainment spans **22.1 percentage points**. The fact that attendance rates appear similar does **not** establish why academic outcomes differ. Attendance comes from all grant-month activity; growth metrics come from submitted reporting periods, so these percentages have different record bases and denominators. The synthetic outcomes generator intentionally links attendance with growth and includes grant, duration and random effects.

### Outcome reporting coverage

Of 775 reporting obligations, **716 (92.4%) were submitted**; all submitted reports have one attendance outcome and one growth outcome. The **59 unsubmitted reports have no outcome records**, and **four grants have no submitted academic outcomes**. The 59.5% growth attainment figure therefore describes eligible reported growth measurements only, not all required obligations or individual students.

**Management action:** investigate College & Career Readiness and Mathematics Tutoring measurement practices and reporting-period comparability; validate the 8-point assessment growth target before judging relative effectiveness or reallocating funding. Classify the 84,833 student-session gap using scheduling/absence reason codes instead of assuming all are no-shows.

## 4. Methodology and data provenance

### Real reference data and synthetic portfolio design

- **Real data:** 2,577 Arizona public-school reference records from NCES Common Core of Data / ElSi (primarily 2024-25); identifiers, locations, and school characteristics. Reference enrollment does not measure actual FY2026 grant program participation.
- **Selection:** 200 nonrepresentatively selected schools from an eligible pool of open, regular schools with reported enrollment >=100; deterministic sampling. The 250 fictional grants include 150 single-grant schools and 50 two-grant schools, with different program areas per school.
- **Simulated award period:** July 1, 2025 through June 30, 2026. This is distinct from the NCES reference year.
- **Fixed compliance date:** November 1, 2026. Reporting status and overdue days are snapshot calculations and do not automatically update when the dashboard is opened later.
- **Deterministic generation:** documented seeds and validation checks are implemented in the project scripts; the data are designed to demonstrate analytics, not to represent population-level estimates.

### Table inventory and row grain

| Table | One record represents | Rows | Key |
|---|---|---:|---|
| NCES school reference | One school | 2,577 | `school_id` |
| Synthetic grants | One grant associated with a school and program | 250 | `grant_id` |
| Synthetic expenditures | One expenditure transaction | 3,238 | `expenditure_id` |
| Synthetic reports | One required report for a grant and period | 775 | `report_id` |
| Synthetic monthly operations | One grant in one calendar month | 3,000 | `metric_id`; (`grant_id`, `reporting_month`) unique |
| Synthetic outcomes | One metric on a submitted report | 1,432 | `outcome_id` |

A school can have more than one grant, a grant can have many transactions and reports, and reports can have two outcome records. **Aggregate facts to the intended grain before joining**; joining multiple one-to-many tables on the grant ID and then summing rows can substantially inflate award and spending totals. Treat IDs as strings; do not group by non-unique school names.

### Core KPI dictionary

| Metric / field | Calculation / definition | What it does **not** measure |
|---|---|---|
| `award_amount` | Authorized amount on each grant; total is sum over grants | Cash disbursement or actual spending |
| `amount_spent` | Expenditure amount; sum over transactions | Amount obligated but not spent |
| Funding remaining | Sum awards minus sum expenditures | Unrestricted or necessarily available cash |
| Funding utilization | `SUM(amount_spent) / SUM(award_amount)` | A normative success or compliance score |
| On-time rate | On-time reports / all required reporting obligations = `616/775` | Only the reports already submitted |
| Overdue reports | Unsubmitted obligations whose deadline preceded the fixed snapshot | Current real-time compliance on the dashboard viewing date |
| Grants needing follow-up | Distinct grants with >=1 overdue report | Total overdue reports |
| `student_sessions_scheduled` | Student-session opportunities scheduled in a grant-month | Unique tutoring meetings or distinct students |
| `student_sessions_attended` | Student-session opportunities attended in a grant-month | Unique participants across the year |
| Session attendance rate | `SUM(attended)/SUM(scheduled)` = `566,547/651,380` | Unweighted mean of grant-month attendance percentages |
| `students_served` | Distinct participants within **one grant-month** | Unduplicated annual participants across grants and months |
| `active_tutors` | Tutor count within **one grant-month** | Unique tutors employed for the full year |
| `target_students` | Planned distinct participants for **one grant** | Actual served count or unduplicated cross-grant total |
| `attendance_rate` outcome | Report-period session-weighted rate from monthly operations; target 0.90 | Separate independent attendance data or individual attendance |
| `assessment_growth_points` outcome | Fictional report-level average assessment improvement (0-20 modeled point scale), target 8.0 points | Real assessments, verified pre/post scores, or student-level gains |
| Growth target attainment | `COUNTIF(assessment_growth_points actual >= target) / COUNT(eligible assessment_growth_points)` for **submitted reports** = `426/716` | Percentage of individual students who improved |

There were **716 submitted reports** (616 on time plus 100 late); each has two outcomes: one `attendance_rate` ratio record and one `assessment_growth_points` record, for **1,432 outcomes**. The **59 unsubmitted/overdue reports have no outcomes**, so outcome attainment describes available submitted-report records rather than all required obligations. Four grants have no submitted outcome records.

The report-level academic growth generator deliberately incorporates an association with attendance, persistent grant effects, reporting-period duration and random noise. The scale is **not** tied to a validated standardized assessment. The source model's attendance-growth correlation is therefore a design choice, not evidence of an educational effect.

## 5. Limitations and decision safeguards

1. **Synthetic outcomes:** Nothing in the synthetic tables describes actual school grants, spending, reporting, or learning.
2. **Selection and generalizability:** The selected 200 schools are not representative of the entire Arizona public school population; this is not an inferential evaluation.
3. **Measurement unit:** Growth target attainment counts *report-level metrics*, not students, and repeat reports within grants are not independent student observations.
4. **Assessment scale and period:** Fictional growth units are not a published education-standard assessment scale. Quarter-, half-year and annual reports have different durations; program comparisons are not fully standardized.
5. **Attendance association:** The data-generation process intentionally links attendance and growth, so correlation is not causal proof.
6. **Reporting missingness:** Outcome summaries exclude unsubmitted reports. Missing reports could create selection bias in a real system.
7. **Financial interpretation:** Unspent balance does not establish waste, noncompliance, or available cash; timing, contracts and program commitments matter.
8. **Compliance aging:** The November 1, 2026 compliance snapshot differs from the December 17 dashboard view date; do not call it live.
9. **Data freshness QA:** Page 4 shows a partial-refresh notice in the dashboard screenshot. Verify connected-source freshness before treating displayed numbers as a production-ready live report.
10. **County comparisons:** Compare overdue rates using all required reports as denominators, and inspect small sample sizes before identifying disproportionate risk.

## 6. Proposed 90-day action plan

| Period | Owner | Action | Evidence of completion |
|---|---|---|---|
| Days 0-30 | Grant operations | Prioritize five repeat-overdue grants, then remaining 49 single-overdue grants | Case owners, verified documentation, closure tracking |
| Days 0-30 | Finance / grants | Reconcile $7.40M remaining with timelines and obligations | Award-level reconciliation and risk flags |
| Days 31-60 | Program operations | Classify attendance gaps and investigate patterns | Missed-session reason categories and trends |
| Days 31-60 | Evaluation / analytics | Compare attendance vs. growth by program; validate period lengths and all 716 eligible records | KPI denominators, attainment coverage, comparability memo |
| Days 61-90 | Program leadership | Establish monthly governance meeting | KPI scorecard, actions, owners and follow-through |

## Documentation and references

- [Interactive Looker Studio dashboard](https://datastudio.google.com/u/0/reporting/bd3477ef-8372-42ef-b220-5315f5081232) - FY2025-26 synthetic demo, all filters = All, screenshots reviewed December 17, 2026.
- [GitHub repository](https://github.com/Nluc157/k12-grant-operations-monitor)
- [Synthetic data model](https://github.com/Nluc157/k12-grant-operations-monitor/blob/main/docs/synthetic_data_model.md) - source-to-variable definitions, simulation logic and snapshot.
- [NCES data dictionary](https://github.com/Nluc157/k12-grant-operations-monitor/blob/main/docs/data_dictionary.md) - school variables and handling of missing values.
- [BigQuery analytical SQL](https://github.com/Nluc157/k12-grant-operations-monitor/blob/main/sql/bigquery_grant_operations.sql) - grant, financial, compliance, monthly and outcome calculations.

**Reproduction note:** The new program and county comparisons were calculated directly from the version-controlled `data/synthetic/` CSV files and school reference identifiers using the same logical aggregation grains as the documented BigQuery views. They were not claimed as fresh executions of live BigQuery jobs. Financial balances are displayed rounded to whole dollars in the executive table.

*All numerical outcomes are fictional demonstration values; cite and reuse only with this disclosure.*
