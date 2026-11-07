
SELECT
    COUNT(*) AS total_outcomes,
    COUNT(DISTINCT outcome_id) AS unique_outcomes,
    COUNT(DISTINCT report_id) AS reports_represented,
    COUNTIF(metric_name = 'attendance_rate') AS attendance_records,
    COUNTIF(metric_name = 'assessment_growth_points') AS growth_records,
    ROUND(
        AVG(
            IF(
                metric_name = 'assessment_growth_points',
                actual_value,
                NULL
            )
        ), 2
    ) AS average_growth
FROM
    `my-project-7-5-391917.k12_grant_operations.synthetic_outcomes`;


-- Cross-table referential integrity validation

WITH validation_results AS (

    -- Grants must reference existing NCES schools.
    SELECT
        'Grants to NCES Schools' AS validation,
        COUNTIF(s.school_id IS NULL) AS issues
    FROM
        `my-project-7-5-391917.k12_grant_operations.synthetic_grants` g
    LEFT JOIN
        `my-project-7-5-391917.k12_grant_operations.nces_az_schools` s
    ON g.school_id = s.school_id

    UNION ALL

    -- Expenditures must reference existing grants.
    SELECT
        'Expenditures to Grants',
        COUNTIF(g.grant_id IS NULL)
    FROM
        `my-project-7-5-391917.k12_grant_operations.synthetic_expenditures` e
    LEFT JOIN
        `my-project-7-5-391917.k12_grant_operations.synthetic_grants` g
    ON e.grant_id = g.grant_id

    UNION ALL

    -- Compliance reports must reference existing grants.
    SELECT
        'Reports to Grants',
        COUNTIF(g.grant_id IS NULL)
    FROM
        `my-project-7-5-391917.k12_grant_operations.synthetic_reports` r
    LEFT JOIN
        `my-project-7-5-391917.k12_grant_operations.synthetic_grants` g
    ON r.grant_id = g.grant_id

    UNION ALL

    -- Monthly operations must reference existing grants.
    SELECT
        'Monthly Operations to Grants',
        COUNTIF(g.grant_id IS NULL)
    FROM
        `my-project-7-5-391917.k12_grant_operations.synthetic_monthly_operations` m
    LEFT JOIN
        `my-project-7-5-391917.k12_grant_operations.synthetic_grants` g
    ON m.grant_id = g.grant_id

    UNION ALL

    -- Outcomes must reference submitted reports.
    SELECT
        'Outcomes to Submitted Reports',
        COUNTIF(
            r.report_id IS NULL
            OR r.submission_date IS NULL
        )
    FROM
        `my-project-7-5-391917.k12_grant_operations.synthetic_outcomes` o
    LEFT JOIN
        `my-project-7-5-391917.k12_grant_operations.synthetic_reports` r
    ON o.report_id = r.report_id
)

SELECT *
FROM validation_results
ORDER BY validation;


-- Financial reconciliation: Awards vs. Expenditures

WITH spending_by_grant AS (

    SELECT
        grant_id,
        SUM(amount_spent) AS total_spent
    FROM
        `my-project-7-5-391917.k12_grant_operations.synthetic_expenditures`
    GROUP BY
        grant_id

)

SELECT
    COUNT(*) AS total_grants,

    SUM(g.award_amount) AS total_awarded,

    SUM(COALESCE(s.total_spent, 0)) AS total_spent,

    SUM(
        g.award_amount - COALESCE(s.total_spent, 0)
    ) AS remaining_funding,

    ROUND(
        SAFE_DIVIDE(
            SUM(COALESCE(s.total_spent, 0)),
            SUM(g.award_amount)
        ) * 100,
        2
    ) AS utilization_percentage,

    COUNTIF(
        COALESCE(s.total_spent, 0) > g.award_amount
    ) AS grants_over_budget

FROM
    `my-project-7-5-391917.k12_grant_operations.synthetic_grants` g

LEFT JOIN
    spending_by_grant s

ON
    g.grant_id = s.grant_id;


WITH spending_by_grant AS (
    SELECT
        grant_id,
        SUM(amount_spent) AS total_spent
    FROM
        `my-project-7-5-391917.k12_grant_operations.synthetic_expenditures`
    GROUP BY
        grant_id
)

SELECT
    g.grant_id,
    g.school_id,
    g.award_amount,
    COALESCE(s.total_spent, 0) AS total_spent,
    g.award_amount - COALESCE(s.total_spent, 0)
        AS remaining_funding

FROM
    `my-project-7-5-391917.k12_grant_operations.synthetic_grants` g

LEFT JOIN
    spending_by_grant s

ON
    g.grant_id = s.grant_id

ORDER BY
    g.grant_id

LIMIT 10;


-- =====================================================
-- 05. ATTENDANCE RECONCILIATION
-- Verify reported attendance rates against monthly
-- tutoring activity for each submitted report.
-- =====================================================

WITH submitted_reports AS (

    SELECT
        report_id,
        grant_id,
        period_start,
        period_end
    FROM
        `my-project-7-5-391917.k12_grant_operations.synthetic_reports`
    WHERE
        submission_date IS NOT NULL

),

attendance_by_report AS (

    SELECT
        r.report_id,
        COUNT(m.reporting_month) AS months_covered,
        SUM(m.student_sessions_scheduled) AS sessions_scheduled,
        SUM(m.student_sessions_attended) AS sessions_attended

    FROM submitted_reports r

    LEFT JOIN
        `my-project-7-5-391917.k12_grant_operations.synthetic_monthly_operations` m

    ON
        r.grant_id = m.grant_id
        AND m.reporting_month BETWEEN r.period_start AND r.period_end

    GROUP BY
        r.report_id

),

reconciled AS (

    SELECT
        r.report_id,

        DATE_DIFF(
            DATE_TRUNC(r.period_end, MONTH),
            DATE_TRUNC(r.period_start, MONTH),
            MONTH
        ) + 1 AS expected_months,

        a.months_covered,

        o.actual_value AS reported_attendance_rate,


        ROUND(
            SAFE_DIVIDE(
                CAST(a.sessions_attended AS NUMERIC),
                CAST(a.sessions_scheduled AS NUMERIC)
            ),
            4,
            'ROUND_HALF_EVEN'
        ) AS calculated_attendance_rate


    FROM submitted_reports r

    LEFT JOIN attendance_by_report a
        ON r.report_id = a.report_id

    LEFT JOIN
        `my-project-7-5-391917.k12_grant_operations.synthetic_outcomes` o

    ON
        r.report_id = o.report_id
        AND o.metric_name = 'attendance_rate'

)

SELECT
    COUNT(*) AS reports_checked,

    COUNTIF(
        reported_attendance_rate IS NULL
    ) AS missing_attendance_outcomes,

    COUNTIF(
        months_covered != expected_months
    ) AS incomplete_reporting_periods,

    COUNTIF(
        calculated_attendance_rate IS NULL
    ) AS undefined_attendance_rates,

    COUNTIF(
        ABS(
            reported_attendance_rate
            - calculated_attendance_rate
        ) > 0.000001
    ) AS attendance_mismatches

FROM reconciled;


-- =====================================================
-- 06. COMPLIANCE REPORTING ANALYSIS
-- Measure submission timeliness and overdue reports.
-- =====================================================

SELECT
    COUNT(*) AS total_reports,

    COUNT(DISTINCT grant_id) AS grants_with_reports,

    COUNTIF(
        report_status = 'On Time'
    ) AS on_time_reports,

    COUNTIF(
        report_status = 'Late'
    ) AS late_reports,

    COUNTIF(
        report_status = 'Overdue'
    ) AS overdue_reports,

    COUNTIF(
        submission_date IS NOT NULL
    ) AS submitted_reports,

    COUNT(DISTINCT IF(
        report_status = 'Overdue',
        grant_id,
        NULL
    )) AS grants_with_overdue_reports,

    ROUND(
        SAFE_DIVIDE(
            COUNTIF(report_status = 'On Time'),
            COUNT(*)
        ) * 100,
        2
    ) AS on_time_compliance_pct,

    ROUND(
        SAFE_DIVIDE(
            COUNTIF(submission_date IS NOT NULL),
            COUNT(*)
        ) * 100,
        2
    ) AS submission_rate_pct

FROM
    `my-project-7-5-391917.k12_grant_operations.synthetic_reports`;



-- =====================================================
-- 07. GRANT-LEVEL COMPLIANCE ANALYSIS
-- Identify grants with overdue reporting obligations.
-- =====================================================

WITH compliance_by_grant AS (

    SELECT
        grant_id,

        COUNT(*) AS total_reports,

        COUNTIF(
            report_status = 'On Time'
        ) AS on_time_reports,

        COUNTIF(
            report_status = 'Late'
        ) AS late_reports,

        COUNTIF(
            report_status = 'Overdue'
        ) AS overdue_reports

    FROM
        `my-project-7-5-391917.k12_grant_operations.synthetic_reports`

    GROUP BY grant_id

)

SELECT
    g.grant_id,
    g.school_id,
    g.program_area,

    c.total_reports,
    c.on_time_reports,
    c.late_reports,
    c.overdue_reports,

    ROUND(
        SAFE_DIVIDE(
            c.on_time_reports,
            c.total_reports
        ) * 100,
        2
    ) AS on_time_rate_pct,

    CASE
        WHEN c.overdue_reports > 0
            THEN 'Needs Follow-Up'
        ELSE 'No Overdue Reports'
    END AS compliance_status

FROM
    `my-project-7-5-391917.k12_grant_operations.synthetic_grants` g

LEFT JOIN
    compliance_by_grant c

ON
    g.grant_id = c.grant_id

ORDER BY
    c.overdue_reports DESC,
    on_time_rate_pct ASC,
    g.grant_id;



-- =====================================================
-- 08. CREATE GRANT FINANCIALS VIEW
-- Dashboard-ready grant-level financial metrics.
-- =====================================================

CREATE OR REPLACE VIEW
    `my-project-7-5-391917.k12_grant_operations.vw_grant_financials`
AS

WITH spending_by_grant AS (

    SELECT
        grant_id,
        SUM(amount_spent) AS total_spent

    FROM
        `my-project-7-5-391917.k12_grant_operations.synthetic_expenditures`

    GROUP BY
        grant_id

)

SELECT
    g.grant_id,
    g.school_id,
    g.program_area,
    g.award_amount,

    COALESCE(s.total_spent, 0)
        AS total_spent,

    g.award_amount - COALESCE(s.total_spent, 0)
        AS remaining_funding,

    ROUND(
        SAFE_DIVIDE(
            COALESCE(s.total_spent, 0),
            g.award_amount
        ) * 100,
        2
    ) AS utilization_pct,

    CASE
        WHEN COALESCE(s.total_spent, 0) > g.award_amount
            THEN 'Over Budget'
        ELSE 'Within Budget'
    END AS budget_status

FROM
    `my-project-7-5-391917.k12_grant_operations.synthetic_grants` g

LEFT JOIN
    spending_by_grant s

ON
    g.grant_id = s.grant_id;


-- Validate the grant financials view

SELECT
    COUNT(*) AS total_grants,
    COUNT(DISTINCT grant_id) AS unique_grants,
    SUM(award_amount) AS total_awarded,
    SUM(total_spent) AS total_spent,
    SUM(remaining_funding) AS remaining_funding,
    COUNTIF(budget_status = 'Over Budget')
        AS grants_over_budget
FROM
    `my-project-7-5-391917.k12_grant_operations.vw_grant_financials`;



-- =====================================================
-- 09. CREATE GRANT COMPLIANCE VIEW
-- Dashboard-ready compliance metrics by grant.
-- =====================================================

CREATE OR REPLACE VIEW
    `my-project-7-5-391917.k12_grant_operations.vw_grant_compliance`
AS

WITH compliance_by_grant AS (

    SELECT
        grant_id,

        COUNT(*) AS total_reports,

        COUNTIF(
            report_status = 'On Time'
        ) AS on_time_reports,

        COUNTIF(
            report_status = 'Late'
        ) AS late_reports,

        COUNTIF(
            report_status = 'Overdue'
        ) AS overdue_reports,

        COUNTIF(
            submission_date IS NOT NULL
        ) AS submitted_reports

    FROM
        `my-project-7-5-391917.k12_grant_operations.synthetic_reports`

    GROUP BY grant_id
)

SELECT
    g.grant_id,
    g.school_id,
    g.program_area,

    COALESCE(c.total_reports, 0) AS total_reports,
    COALESCE(c.on_time_reports, 0) AS on_time_reports,
    COALESCE(c.late_reports, 0) AS late_reports,
    COALESCE(c.overdue_reports, 0) AS overdue_reports,
    COALESCE(c.submitted_reports, 0) AS submitted_reports,

    ROUND(
        SAFE_DIVIDE(
            c.on_time_reports,
            c.total_reports
        ) * 100,
        2
    ) AS on_time_rate_pct,

    CASE
        WHEN c.total_reports IS NULL
            THEN 'No Reports'
        WHEN c.overdue_reports > 0
            THEN 'Needs Follow-Up'
        ELSE 'No Overdue Reports'
    END AS compliance_status

FROM
    `my-project-7-5-391917.k12_grant_operations.synthetic_grants` g

LEFT JOIN
    compliance_by_grant c

ON
    g.grant_id = c.grant_id;


-- Validate the grant compliance view

SELECT
    COUNT(*) AS total_grants,

    COUNT(DISTINCT grant_id) AS unique_grants,

    SUM(total_reports) AS total_reports,

    SUM(overdue_reports) AS overdue_reports,

    COUNTIF(
        compliance_status = 'Needs Follow-Up'
    ) AS grants_needing_follow_up,

    COUNTIF(
        compliance_status = 'No Overdue Reports'
    ) AS grants_without_overdue_reports

FROM
    `my-project-7-5-391917.k12_grant_operations.vw_grant_compliance`;



-- =====================================================
-- 11. CREATE MONTHLY OPERATIONS LEDGER
-- One row per grant and reporting month.
-- =====================================================

CREATE OR REPLACE VIEW
`my-project-7-5-391917.k12_grant_operations.vw_grant_monthly_ledger`
AS

WITH spending_by_month AS (

    -- Sum transactions at the grant-month level.
    SELECT
        grant_id,
        DATE_TRUNC(transaction_date, MONTH) AS reporting_month,
        SUM(amount_spent) AS monthly_spending

    FROM
        `my-project-7-5-391917.k12_grant_operations.synthetic_expenditures`

    GROUP BY
        grant_id,
        reporting_month
),

monthly_base AS (

    -- Preserve all monthly operational records.
    SELECT
        m.metric_id,
        m.grant_id,
        g.school_id,
        g.program_area,
        m.reporting_month,
        m.activity_status,

        g.award_amount,

        m.active_tutors,
        m.students_served,
        m.student_sessions_scheduled,
        m.student_sessions_attended,

        COALESCE(s.monthly_spending, 0)
            AS monthly_spending,

        SAFE_DIVIDE(
            m.student_sessions_attended,
            m.student_sessions_scheduled
        ) AS attendance_rate,

        SAFE_DIVIDE(
            m.students_served,
            m.active_tutors
        ) AS students_per_tutor

    FROM
        `my-project-7-5-391917.k12_grant_operations.synthetic_monthly_operations` m

    LEFT JOIN
        `my-project-7-5-391917.k12_grant_operations.synthetic_grants` g
        ON m.grant_id = g.grant_id

    LEFT JOIN spending_by_month s
        ON m.grant_id = s.grant_id
        AND m.reporting_month = s.reporting_month
),

monthly_running_totals AS (

    SELECT
        *,

        SUM(monthly_spending) OVER (
            PARTITION BY grant_id
            ORDER BY reporting_month
            ROWS BETWEEN UNBOUNDED PRECEDING
            AND CURRENT ROW
        ) AS cumulative_spending

    FROM monthly_base
)

SELECT
    *,

    award_amount - cumulative_spending
        AS remaining_budget,

    ROUND(
        SAFE_DIVIDE(
            cumulative_spending,
            award_amount
        ) * 100,
        2
    ) AS budget_utilization_pct

FROM monthly_running_totals;


-- Validate monthly ledger structure and totals.

SELECT
    COUNT(*) AS total_rows,

    COUNT(DISTINCT metric_id) AS unique_records,

    COUNT(DISTINCT grant_id) AS total_grants,

    COUNT(DISTINCT reporting_month) AS months,

    SUM(monthly_spending) AS total_spent,

    SUM(student_sessions_scheduled) AS total_scheduled,

    SUM(student_sessions_attended) AS total_attended

FROM
    `my-project-7-5-391917.k12_grant_operations.vw_grant_monthly_ledger`;



-- =====================================================
-- 13. CREATE GRANT OUTCOMES VIEW
-- Aggregate submitted student outcome metrics by grant.
-- All program outcomes are synthetic.
-- =====================================================

CREATE OR REPLACE VIEW
`my-project-7-5-391917.k12_grant_operations.vw_grant_outcomes`
AS

WITH outcomes_by_grant AS (

    SELECT
        r.grant_id,

        COUNT(DISTINCT r.report_id)
            AS reports_with_outcomes,

        COUNTIF(o.metric_name = 'attendance_rate')
            AS attendance_outcomes,

        ROUND(
            AVG(IF(
                o.metric_name = 'attendance_rate',
                o.actual_value,
                NULL
            )) * 100,
            2
        ) AS avg_report_attendance_pct,

        COUNTIF(
            o.metric_name = 'attendance_rate'
            AND o.actual_value >= o.target_value
        ) AS attendance_target_met_reports,

        COUNTIF(
            o.metric_name = 'assessment_growth_points'
        ) AS growth_outcomes,

        ROUND(
            AVG(IF(
                o.metric_name = 'assessment_growth_points',
                o.actual_value,
                NULL
            )),
            2
        ) AS avg_assessment_growth_points,

        COUNTIF(
            o.metric_name = 'assessment_growth_points'
            AND o.actual_value >= o.target_value
        ) AS growth_target_met_reports

    FROM
        `my-project-7-5-391917.k12_grant_operations.synthetic_reports` r

    INNER JOIN
        `my-project-7-5-391917.k12_grant_operations.synthetic_outcomes` o

    ON r.report_id = o.report_id

    WHERE r.submission_date IS NOT NULL

    GROUP BY r.grant_id
)

SELECT
    g.grant_id,
    g.school_id,
    g.program_area,

    COALESCE(o.reports_with_outcomes, 0)
        AS reports_with_outcomes,

    COALESCE(o.attendance_outcomes, 0)
        AS attendance_outcomes,

    o.avg_report_attendance_pct,

    COALESCE(o.attendance_target_met_reports, 0)
        AS attendance_target_met_reports,

    COALESCE(o.growth_outcomes, 0)
        AS growth_outcomes,

    o.avg_assessment_growth_points,

    COALESCE(o.growth_target_met_reports, 0)
        AS growth_target_met_reports,

    ROUND(
        SAFE_DIVIDE(
            o.growth_target_met_reports,
            o.growth_outcomes
        ) * 100,
        2
    ) AS growth_target_met_pct,

    CASE
        WHEN o.reports_with_outcomes IS NULL
            THEN 'No Submitted Outcomes'
        ELSE 'Outcomes Available'
    END AS outcome_data_status

FROM
    `my-project-7-5-391917.k12_grant_operations.synthetic_grants` g

LEFT JOIN outcomes_by_grant o
    ON g.grant_id = o.grant_id;


-- Validate grant-level outcomes view.

SELECT
    COUNT(*) AS total_grants,

    COUNT(DISTINCT grant_id) AS unique_grants,

    SUM(reports_with_outcomes) AS submitted_reports,

    SUM(attendance_outcomes) AS attendance_records,

    SUM(growth_outcomes) AS growth_records,

    SUM(growth_target_met_reports)
        AS growth_targets_met,

    COUNTIF(
        outcome_data_status = 'No Submitted Outcomes'
    ) AS grants_without_submitted_outcomes

FROM
    `my-project-7-5-391917.k12_grant_operations.vw_grant_outcomes`;



-- =====================================================
-- 15. CREATE REPORT COMPLIANCE DETAIL VIEW
-- One row per reporting obligation.
-- School information from real NCES reference data.
-- Grant reporting information is synthetic.
-- =====================================================

CREATE OR REPLACE VIEW
`my-project-7-5-391917.k12_grant_operations.vw_report_compliance_detail`
AS

SELECT
    r.report_id,
    r.grant_id,

    -- Grant information
    g.school_id,
    g.program_area,
    g.reporting_frequency,

    -- NCES school information
    s.school_name,
    s.city,
    s.county,
    s.locale,

    -- Reporting information
    r.period_start,
    r.period_end,
    r.due_date,
    r.submission_date,
    r.as_of_date,
    r.report_status,
    r.days_late,

    -- Submission classification
    CASE
        WHEN r.submission_date IS NOT NULL
            THEN 'Submitted'
        ELSE 'Not Submitted'
    END AS submission_status,

    -- Operational follow-up classification
    CASE
        WHEN r.report_status = 'Overdue'
            THEN 'Needs Follow-Up'
        WHEN r.report_status = 'Late'
            THEN 'Submitted Late'
        WHEN r.report_status = 'On Time'
            THEN 'On Time'
        ELSE 'Review Status'
    END AS follow_up_status,

    -- Days overdue at the fixed reporting snapshot
    CASE
        WHEN r.report_status = 'Overdue'
            THEN GREATEST(
                DATE_DIFF(
                    r.as_of_date,
                    r.due_date,
                    DAY
                ),
                0
            )
        ELSE 0
    END AS days_overdue_at_snapshot

FROM
    `my-project-7-5-391917.k12_grant_operations.synthetic_reports` r

LEFT JOIN
    `my-project-7-5-391917.k12_grant_operations.synthetic_grants` g

ON r.grant_id = g.grant_id

LEFT JOIN
    `my-project-7-5-391917.k12_grant_operations.nces_az_schools` s

ON g.school_id = s.school_id;


-- Validate report compliance detail view

SELECT
    COUNT(*) AS total_reports,

    COUNT(DISTINCT report_id) AS unique_reports,

    COUNTIF(school_name IS NULL)
        AS missing_school_names,

    COUNTIF(report_status = 'On Time')
        AS on_time_reports,

    COUNTIF(report_status = 'Late')
        AS late_reports,

    COUNTIF(report_status = 'Overdue')
        AS overdue_reports,

    COUNT(DISTINCT IF(
        report_status = 'Overdue',
        grant_id,
        NULL
    )) AS grants_with_overdue_reports

FROM
    `my-project-7-5-391917.k12_grant_operations.vw_report_compliance_detail`;



-- =====================================================
-- 17. CREATE UNIFIED GRANT PORTFOLIO VIEW
-- One row per grant with financial, compliance,
-- outcome, and NCES school-reference attributes.
-- Grant activity and outcomes are synthetic.
-- =====================================================

CREATE OR REPLACE VIEW
`my-project-7-5-391917.k12_grant_operations.vw_grant_portfolio`
AS

SELECT
    -- Grant identification
    g.grant_id,
    g.school_id,
    g.program_area,
    g.reporting_frequency,
    g.target_students,
    g.award_date,
    g.start_date,
    g.end_date,

    -- Real NCES school context (2024-25)
    s.school_name,
    s.agency_name,
    s.city,
    s.county,
    s.locale,
    s.school_level,
    s.school_type,
    s.charter_school,

    s.total_students AS nces_enrollment,
    s.fte_teachers AS nces_teacher_fte,

    ROUND(
        SAFE_DIVIDE(
            s.total_students,
            s.fte_teachers
        ),
        2
    ) AS students_per_teacher_fte,

    -- Financial metrics
    f.award_amount,
    f.total_spent,
    f.remaining_funding,
    f.utilization_pct,
    f.budget_status,

    -- Compliance metrics
    c.total_reports,
    c.on_time_reports,
    c.late_reports,
    c.overdue_reports,
    c.submitted_reports,
    c.on_time_rate_pct,
    c.compliance_status,

    -- Simulated outcome metrics
    o.reports_with_outcomes,
    o.avg_report_attendance_pct,
    o.avg_assessment_growth_points,
    o.growth_target_met_pct,
    o.outcome_data_status,

    -- Operational prioritization
    CASE
        WHEN c.overdue_reports > 0
            THEN 'Needs Follow-Up'

        WHEN f.budget_status = 'Over Budget'
            THEN 'Over Budget'

        WHEN o.outcome_data_status = 'No Submitted Outcomes'
            THEN 'Review Outcome Coverage'

        ELSE 'No Immediate Alert'
    END AS action_priority

FROM
    `my-project-7-5-391917.k12_grant_operations.synthetic_grants` g

LEFT JOIN
    `my-project-7-5-391917.k12_grant_operations.nces_az_schools` s
    ON g.school_id = s.school_id

LEFT JOIN
    `my-project-7-5-391917.k12_grant_operations.vw_grant_financials` f
    ON g.grant_id = f.grant_id

LEFT JOIN
    `my-project-7-5-391917.k12_grant_operations.vw_grant_compliance` c
    ON g.grant_id = c.grant_id

LEFT JOIN
    `my-project-7-5-391917.k12_grant_operations.vw_grant_outcomes` o
    ON g.grant_id = o.grant_id;



-- Validate unified grant portfolio

SELECT
    COUNT(*) AS total_records,

    COUNT(DISTINCT grant_id) AS unique_grants,

    COUNT(DISTINCT school_id) AS unique_schools,

    COUNTIF(school_name IS NULL)
        AS missing_school_names,

    COUNTIF(award_amount IS NULL)
        AS missing_financial_records,

    COUNTIF(compliance_status IS NULL)
        AS missing_compliance_records,

    SUM(award_amount) AS total_awarded,

    SUM(total_spent) AS total_spent,

    SUM(overdue_reports) AS overdue_reports,

    COUNTIF(
        action_priority = 'Needs Follow-Up'
    ) AS grants_needing_follow_up,

    COUNTIF(
        outcome_data_status = 'No Submitted Outcomes'
    ) AS grants_without_outcomes

FROM
    `my-project-7-5-391917.k12_grant_operations.vw_grant_portfolio`;







