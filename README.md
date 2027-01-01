# K–12 Grant Operations Monitor

**An end-to-end education analytics project for monitoring grant funding, reporting compliance, tutoring delivery, and academic outcome targets.**

Built with Python, pandas, NumPy, Google BigQuery, SQL, Looker Studio, pytest, and GitHub Actions.

## Executive Summary

Education organizations need reliable visibility into how grant funds are spent, whether reporting obligations are fulfilled, and whether student-support programs are meeting operational and academic targets. This project demonstrates how an analyst can transform disconnected source datasets into a unified monitoring solution that supports financial oversight, compliance follow-up, and program improvement.

The solution combines real Arizona public-school reference data from the National Center for Education Statistics (NCES) with five interconnected synthetic operational datasets. It includes a cloud-based analytical model, a four-page interactive dashboard, and an automated Data Quality Gatekeeper that detects, logs, and quarantines invalid records.

| Project scope | Result |
|---|---:|
| Cleaned NCES school reference records | 2,577 |
| Simulated grants | 250 |
| Synthetic operational records across five tables | 8,695 |
| Simulated expenditures | $29.31M |
| Interactive dashboard pages | 4 |
| Deliberately injected quality issues detected | 24 of 24 |
| Automated Python tests | 4 passed |

**Data disclaimer:** Only the NCES school reference data is real. All grant awards, expenditures, compliance records, tutoring activities, and outcomes are simulated. The project does not evaluate or make claims about the actual funding, performance, or compliance of any school.

## Business Problem

Grant administrators and education program managers often need to answer financial, compliance, and service-delivery questions across multiple data sources. Inconsistent identifiers, missing values, duplicate records, and incompatible reporting periods can undermine the reliability of those answers.

This project addresses four monitoring questions:

- **Financial oversight:** How much grant funding has been spent, and where should remaining balances be investigated?
- **Compliance:** Which reporting obligations are late or overdue, and which grants need follow-up?
- **Operations:** Are scheduled tutoring sessions being attended, and how do participation patterns vary across programs?
- **Outcomes:** How frequently do reported academic growth metrics meet their targets?

## Interactive Dashboard

[Open the K–12 Grant Operations Monitor — Synthetic Demo in Looker Studio](https://datastudio.google.com/u/0/reporting/bd3477ef-8372-42ef-b220-5315f5081232) (subject to report sharing permissions).

**Screenshot disclaimer:** All grant funding, compliance findings, tutoring activities, and outcomes shown below are synthetic and do not reflect the actual funding, performance, or compliance of the named schools.

County and program-area controls enable users to investigate subsets of the synthetic grant portfolio.

### 1. Executive Overview

Summarizes portfolio-wide funding, reporting compliance, and grant activity.

![Executive Overview](docs/images/executive_overview.png)

### 2. Financial Performance

Monitors expenditures, remaining funding, utilization, and monthly spending trends.

![Financial Performance](docs/images/financial_performance.png)

### 3. Compliance Monitoring

Identifies overdue reports and prioritizes grant-level follow-up.

![Compliance Monitoring](docs/images/compliance_monitoring.png)

### 4. Tutoring Operations & Outcomes

Tracks scheduled and attended sessions, attendance rates, and academic growth target attainment.

![Tutoring Operations and Outcomes](docs/images/tutoring_outcomes.png)

## Results and Management Recommendations

The following findings are based exclusively on the simulated operational datasets. They illustrate decisions a grant administrator might make in an analogous real-world setting.

| Portfolio metric | Simulated result |
|---|---:|
| Total reporting obligations | 775 |
| On-time reports | 616 |
| Late reports | 100 |
| Overdue reports | 59 |
| Grants with overdue reports | 54 |
| Tutoring sessions scheduled | 651,380 |
| Tutoring sessions attended | 566,547 |
| Overall session attendance rate | 87.0% |
| Academic growth outcomes meeting target | 426 of 716 (59.5%) |

**Compliance:** Prioritize the 54 simulated grants with overdue reporting obligations. Use the compliance detail view to investigate outstanding submissions.

**Tutoring delivery:** Examine attendance gaps by county, program area, and reporting month to identify where scheduling or participation barriers warrant investigation.

**Academic outcomes:** Investigate programs with low growth-target attainment and review assessment comparability, reporting completeness, and program delivery before attributing differences to effectiveness. The 59.5% figure measures reported growth records meeting target, not the percentage of individual students improving.

**Financial performance:** Use spending trends, remaining balances, and utilization metrics together to guide review. Low utilization alone does not establish a financial problem; grant timing and planned activities also matter.

## Stakeholder Report & Actionable Insights

A professional stakeholder report translates the project's financial, compliance, tutoring operations, and academic outcomes data into actionable recommendations for hypothetical K–12 grant administrators.

**Deliverables:**
- [Stakeholder Report (PDF)](docs/stakeholder_report.pdf)
- [Stakeholder Report (Markdown)](docs/stakeholder_report.md)
- [Supporting SQL Analysis](sql/stakeholder_insights.sql)

### Key Findings

- **Grant compliance:** 54 of 250 grants require reporting follow-up, including five grants with multiple overdue reports.
- **Financial performance:** $29.31M of $36.71M in awarded funding has been spent (79.8% utilization).
- **County-level reporting:** Pima County has a 12.3% overdue reporting rate compared with 7.1% in Maricopa County.
- **Tutoring outcomes:** 87.0% of scheduled sessions were attended, while 59.5% of submitted-report academic growth metrics met their targets.
- **Program comparisons:** Growth target attainment ranges from 45.9% to 68.0% across program areas.

All findings involving grant operations, expenditures, compliance, tutoring, and outcomes are based on synthetic data. They do not represent actual Arizona school performance.

## Data and Methodology

### Architecture

```mermaid
flowchart TD
    A[NCES Arizona public-school reference data] --> B[Python cleaning and validation]
    B --> C[Cleaned NCES reference table]
    C --> D[Synthetic grant and operations generation]
    C --> E[BigQuery source tables]
    D --> E
    E --> F[SQL validation and analytical views]
    F --> G[Four-page Looker Studio dashboard]
    D --> H[Controlled error injection into copies]
    H --> I[Python Data Quality Gatekeeper]
    I --> J[Accepted records, quarantine and audit logs]
    J --> K[Detection verification]
    L[pytest and GitHub Actions] --> I
```

The quality-control demonstration is a separate testing branch of the workflow: corrupted copies and their validated outputs are not automatically loaded into the dashboard.

### Data model

The 2024–25 NCES Common Core of Data (CCD) public-school reference extract was cleaned to standardize identifiers, school characteristics, operational statuses, and reporting flags. Missing enrollment and teacher values are distinguished from records where those measures are not applicable.

| Dataset | Grain | Records |
|---|---|---:|
| NCES school reference | One record per school | 2,577 |
| Synthetic grants | One record per grant | 250 |
| Synthetic expenditures | One record per transaction | 3,238 |
| Synthetic reports | One record per reporting obligation | 775 |
| Synthetic monthly operations | One record per grant-month | 3,000 |
| Synthetic outcomes | One record per reported outcome metric | 1,432 |

Grants reference schools via `school_id`; expenditures, reports, and monthly operations reference grants via `grant_id`; outcomes reference submitted reports via `report_id`.

### SQL modeling and analytical validation

BigQuery is used for referential-integrity checks, financial reconciliation, report-level attendance reconciliation, aggregation, and dashboard-ready analytical views. Grant-level and grant-month-level metrics are kept at appropriate grains to avoid double-counting when joining tables. Portfolio-level rates use aggregate numerators and denominators rather than unweighted averages of grant percentages.

The repository includes 10 documented BigQuery analytical views:

- [Core Grant Operations SQL](sql/bigquery_grant_operations.sql) — Six foundational views covering financial performance, compliance, tutoring operations, academic outcomes, and the unified grant portfolio.
- [NCES Open Schools View](sql/08_create_open_schools_view.sql) — Reusable school-reference view.
- [Dashboard Views](sql/dashboard_views.sql) — Three additional views supporting the interactive Looker Studio dashboard.
- [Stakeholder Insight Queries](sql/stakeholder_insights.sql) — SQL analyses supporting actionable management recommendations.

For complete BigQuery setup instructions, including source table schemas, view creation order, and validation queries, see the [BigQuery Setup Guide](docs/bigquery_setup.md).

## Automated Data Quality Gatekeeper

A separate Python pipeline creates controlled defects in copies of the five synthetic CSVs and validates those copies independently of the injection manifest.

The validator checks required values, unique identifiers, parent-child references, numeric ranges, grant and reporting dates, duplicate grant-month records, and reporting-status consistency. It also evaluates cross-field business rules such as attended sessions not exceeding scheduled sessions.

- **ERROR:** Quarantine invalid records and log the violated rules without modifying source values.
- **WARNING:** Retain records with operational concerns for human review, such as aggregate accepted expenditures exceeding a grant award.
- **Verification:** Compare independently detected issues with the known injection manifest.

| Full synthetic corruption test | Result |
|---|---:|
| Incoming records | 8,704 |
| Accepted records | 8,666 |
| Quarantined records | 38 |
| Error findings | 43 |
| Operational warnings | 2 |
| Known injected issues detected | 24 of 24 (100%) |
| Automated tests | 4 of 4 passed |

The 100% detection rate applies to the controlled set of 24 injected issue markers. It is not a claim of perfect real-world detection or absence of false positives. Several rules may flag the same record, and a defect may cause additional violations elsewhere.

GitHub Actions runs the pytest suite on pushes and pull requests. See [workflow runs](https://github.com/Nluc157/k12-grant-operations-monitor/actions) and the [quality-control methodology](docs/quality_control_methodology.md).

## Technical Skills Demonstrated

| Technology | Application |
|---|---|
| Python, pandas, NumPy | Data cleaning, profiling, synthetic data generation, validation, and exception logging |
| SQL, Google BigQuery | Relational modeling, joins, CTEs, aggregations, window functions, analytical views, and reconciliation |
| Looker Studio | KPI scorecards, interactive filtering, trend analysis, grant-level monitoring, and visual communication |
| pytest | Baseline acceptance, controlled defect detection, preservation of source files, and detection verification |
| Git and GitHub Actions | Version control, documented workflows, and continuous integration |

## Repository Structure

```text
k12-grant-operations-monitor/
├── data/
│   ├── raw/                 # Source NCES extract
│   ├── processed/           # Cleaned NCES reference data
│   ├── synthetic/           # Five simulated operational datasets
│   └── validation/          # Data validation artifacts
├── src/                     # Python scripts 01–11
├── sql/                     # SQL validation and analytical views
├── docs/                    # Data dictionary, data model, quality methodology
│   └── images/              # Dashboard screenshots
├── tests/                   # Automated gatekeeper tests
├── .github/workflows/       # Continuous integration
└── README.md
```

## Reproduce the Python Quality-Control Demonstration

Clone the repository or open a local copy, and run the following commands from the repository root with Python installed. The recorded local test run used Python 3.9.6.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pandas numpy pytest
python src/09_inject_quality_errors.py
python src/10_quality_gatekeeper.py
python src/11_verify_quality_detection.py
python -m pytest -v tests/test_quality_gatekeeper.py
```

Generated demonstration files are saved locally in `data/quality_demo/`, which is intentionally excluded from version control. Original source datasets remain unchanged.

To regenerate the baseline synthetic datasets, run Python scripts `01` through `08` in sequence using the original NCES extract.

To reproduce the BigQuery analytical environment, follow the [BigQuery Setup Guide](docs/bigquery_setup.md). It documents the six source tables, required schemas, SQL view dependencies, creation order, and validation checks against expected synthetic portfolio results.

## Limitations and Next Steps

- Simulated grant and academic outcome data demonstrate analytical methods; they cannot establish actual program effectiveness or causal relationships.
- Reporting dates reflect a fixed synthetic snapshot, not live grant compliance.
- The gatekeeper implements a defined set of high-value checks rather than a comprehensive production data-quality contract. A future enhancement would cascade quarantine to dependent records when parent records are invalid.
- The gatekeeper is a demonstration workflow, not a continuously scheduled ingestion pipeline.
- Future extensions could include automated BigQuery ingestion, incremental monitoring, and validated longitudinal student-level outcomes with appropriate privacy safeguards.

## Documentation and Data Source

- [NCES Common Core of Data](https://nces.ed.gov/ccd/) — public-school reference data
- [Data dictionary](docs/data_dictionary.md)
- [Synthetic data model](docs/synthetic_data_model.md)
- [Data quality methodology](docs/quality_control_methodology.md)
- [BigQuery SQL](sql/bigquery_grant_operations.sql)
