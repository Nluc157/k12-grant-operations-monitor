
-- Objective: Analyze school and enrollment distributions across education agencies.
-- Calculate open-school counts, reported enrollment totals, and missing enrollment.
-- Display the top 15 agencies with at least five open school records.

SELECT
    agency_id,
    agency_name,
    COUNT(*) AS total_schools,
    SUM(total_students) AS total_enrollment,
    COUNTIF(total_students IS NULL) AS missing_enrollment

FROM
    `my-project-7-5-391917.k12_grant_operations.nces_az_schools`

WHERE
    updated_status = '1-Open'

GROUP BY
    agency_id,
    agency_name

HAVING
    COUNT(*) >= 5

ORDER BY
    total_schools DESC

LIMIT 15;