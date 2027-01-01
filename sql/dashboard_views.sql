-- K-12 Grant Operations Monitor | Looker Studio dashboard views
-- Source: BigQuery INFORMATION_SCHEMA.TABLES DDL export supplied by project owner.
-- Reproducible CREATE OR REPLACE VIEW statements; underlying SELECT logic is
-- unchanged from the exported definitions.
-- All grants, expenditures, compliance, tutoring, and outcomes are SYNTHETIC.
-- School reference attributes come from the Arizona NCES source extract.
--
-- Prerequisites: Load the six source tables and execute the foundational view
-- definitions in sql/bigquery_grant_operations.sql (including vw_grant_portfolio,
-- vw_grant_monthly_ledger and vw_grant_outcomes) before running this file.
-- Replace the hard-coded project ID if recreating in another BigQuery project.
-- See docs/bigquery_setup.md for exact creation order and validation queries.

-- --------------------------------------------------------------------
-- Monthly financial trend data: one row per grant and reporting month.
CREATE OR REPLACE VIEW `my-project-7-5-391917.k12_grant_operations.vw_grant_monthly_dashboard`
AS SELECT
  m.grant_id,
  m.reporting_month,
  m.monthly_spending,
  p.county,
  p.program_area
FROM
  `my-project-7-5-391917.k12_grant_operations.vw_grant_monthly_ledger` AS m
LEFT JOIN
  `my-project-7-5-391917.k12_grant_operations.vw_grant_portfolio` AS p
USING (grant_id);

-- --------------------------------------------------------------------
-- Monthly tutoring activity data: one row per grant and reporting month.
CREATE OR REPLACE VIEW `my-project-7-5-391917.k12_grant_operations.vw_grant_monthly_operations_dashboard`
AS SELECT
  m.grant_id,
  m.reporting_month,
  p.school_name,
  p.county,
  p.program_area,
  m.student_sessions_scheduled AS sessions_scheduled,
  m.student_sessions_attended AS sessions_attended,
  m.students_served,
  m.active_tutors
FROM
  `my-project-7-5-391917.k12_grant_operations.vw_grant_monthly_ledger` m
JOIN
  `my-project-7-5-391917.k12_grant_operations.vw_grant_portfolio` p
ON m.grant_id = p.grant_id;

-- --------------------------------------------------------------------
-- Grant-level tutoring sessions and report-level growth attainment totals.
CREATE OR REPLACE VIEW `my-project-7-5-391917.k12_grant_operations.vw_grant_operations_summary`
AS WITH attendance_by_grant AS (
  SELECT
    grant_id,
    SUM(student_sessions_scheduled) AS sessions_scheduled,
    SUM(student_sessions_attended) AS sessions_attended
  FROM
    `my-project-7-5-391917.k12_grant_operations.vw_grant_monthly_ledger`
  GROUP BY grant_id
)
SELECT
  p.grant_id,
  p.school_id,
  p.school_name,
  p.county,
  p.program_area,
  COALESCE(a.sessions_scheduled, 0) AS sessions_scheduled,
  COALESCE(a.sessions_attended, 0) AS sessions_attended,
  COALESCE(o.growth_outcomes, 0) AS growth_outcomes,
  COALESCE(o.growth_target_met_reports, 0) AS growth_targets_met
FROM
  `my-project-7-5-391917.k12_grant_operations.vw_grant_portfolio` p
LEFT JOIN attendance_by_grant a USING (grant_id)
LEFT JOIN
  `my-project-7-5-391917.k12_grant_operations.vw_grant_outcomes` o
USING (grant_id);
