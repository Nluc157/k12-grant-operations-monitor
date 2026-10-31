
-- Objective: Analyze student enrollment across different school types.
-- Calculate total reported enrollment and average enrollment by school type.
-- Exclude zero and missing enrollment values from averages; include only open schools.

SELECT
    school_type,
    COUNT(*) AS total_schools,
    COUNTIF(total_students > 0) AS schools_with_students,
    SUM(total_students) AS total_enrollment,
    ROUND(
        AVG(IF(total_students > 0, total_students, NULL)),
        1
    ) AS average_enrollment

FROM
    `my-project-7-5-391917.k12_grant_operations.nces_az_schools`

WHERE
    updated_status = '1-Open'

GROUP BY
    school_type

ORDER BY
    total_enrollment DESC;