
-- Objective: Evaluate enrollment and teacher staffing data completeness.
-- Calculate missing teacher FTE rates and identify zero or missing enrollment.
-- Compare reporting quality across school types for open schools.

SELECT
    school_type,
    COUNT(*) AS total_schools,

    COUNTIF(fte_teachers IS NOT NULL) AS schools_with_fte,

    COUNTIF(fte_teachers IS NULL) AS schools_missing_fte,

    ROUND(
        100 * COUNTIF(fte_teachers IS NULL) / COUNT(*),
        1
    ) AS missing_fte_percentage,

    COUNTIF(total_students = 0) AS zero_enrollment,

    COUNTIF(total_students IS NULL) AS missing_enrollment

FROM
    `my-project-7-5-391917.k12_grant_operations.nces_az_schools`

WHERE
    updated_status = '1-Open'

GROUP BY
    school_type

ORDER BY
    missing_fte_percentage DESC;