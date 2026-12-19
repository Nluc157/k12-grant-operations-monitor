-- K-12 Grant Operations Monitor | Stakeholder Insight Queries
-- SYNTHETIC DEMONSTRATION ONLY. School identifiers refer to NCES schools,
-- but every grant, compliance, finance, attendance and outcome record is fictional.
-- These queries use existing BigQuery views; they do not create new models.
-- Compliance and overdue-day classifications use a fixed Nov 1, 2026 snapshot.

-- 1. Repeat-overdue grants: rank simulated follow-up cases.
-- The first five grants in the current seeded dataset each have two overdue reports.
SELECT
    grant_id,
    program_area,
    county,
    overdue_reports,
    ROUND(remaining_funding, 2) AS remaining_funding_usd
FROM `my-project-7-5-391917.k12_grant_operations.vw_grant_portfolio`
WHERE overdue_reports >= 2
ORDER BY overdue_reports DESC, remaining_funding DESC, grant_id;

-- 2. County overdue counts AND rates (correct for reporting volume).
-- Caution: small counties have small denominators.
SELECT
    county,
    COUNT(*) AS required_reports,
    COUNTIF(report_status = 'Overdue') AS overdue_reports,
    ROUND(
        100 * SAFE_DIVIDE(COUNTIF(report_status = 'Overdue'), COUNT(*)),
        2
    ) AS overdue_pct
FROM `my-project-7-5-391917.k12_grant_operations.vw_report_compliance_detail`
GROUP BY county
ORDER BY overdue_reports DESC, county;

-- 3. Attendance vs. outcome attainment by program area.
-- Aggregate EACH fact at its native grain before joining; do not join
-- grant-month sessions directly to report metrics (would inflate sums).
WITH attendance_by_program AS (
    SELECT
        program_area,
        SUM(student_sessions_attended) AS sessions_attended,
        SUM(student_sessions_scheduled) AS sessions_scheduled,
        ROUND(
            100 * SAFE_DIVIDE(
                SUM(student_sessions_attended),
                SUM(student_sessions_scheduled)
            ), 2
        ) AS attendance_pct
    FROM `my-project-7-5-391917.k12_grant_operations.vw_grant_monthly_ledger`
    GROUP BY program_area
),
growth_by_program AS (
    SELECT
        program_area,
        SUM(growth_target_met_reports) AS growth_targets_met,
        SUM(growth_outcomes) AS eligible_growth_records,
        ROUND(
            100 * SAFE_DIVIDE(
                SUM(growth_target_met_reports),
                SUM(growth_outcomes)
            ), 2
        ) AS growth_attainment_pct
    FROM `my-project-7-5-391917.k12_grant_operations.vw_grant_outcomes`
    GROUP BY program_area
)
SELECT
    a.program_area,
    a.sessions_scheduled,
    a.sessions_attended,
    a.attendance_pct,
    g.growth_targets_met,
    g.eligible_growth_records,
    g.growth_attainment_pct
FROM attendance_by_program a
JOIN growth_by_program g USING (program_area)
ORDER BY g.growth_attainment_pct DESC;

-- 4. Coverage safeguards (submission-level versus student-level).
SELECT
    COUNT(*) AS required_reports,
    COUNTIF(submission_date IS NOT NULL) AS submitted_reports,
    COUNTIF(report_status = 'Overdue') AS overdue_reports,
    ROUND(100 * SAFE_DIVIDE(COUNTIF(submission_date IS NOT NULL), COUNT(*)), 2)
        AS submitted_report_coverage_pct
FROM `my-project-7-5-391917.k12_grant_operations.synthetic_reports`;

SELECT
    COUNTIF(growth_outcomes = 0) AS grants_without_submitted_growth_metrics,
    SUM(growth_target_met_reports) AS growth_metrics_meeting_target,
    SUM(growth_outcomes) AS eligible_report_level_growth_metrics,
    ROUND(100 * SAFE_DIVIDE(
        SUM(growth_target_met_reports), SUM(growth_outcomes)
    ), 2) AS portfolio_growth_attainment_pct
FROM `my-project-7-5-391917.k12_grant_operations.vw_grant_outcomes`;
