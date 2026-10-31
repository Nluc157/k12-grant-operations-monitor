
-- Objective: Compare charter and noncharter schools across school types.
-- Calculate the number and percentage of charter schools within each category.
-- Includes only schools classified as open.

SELECT
    school_type,
    COUNT(*) AS total_schools,
    COUNTIF(charter_school = '1-Yes') AS charter_schools,
    COUNTIF(charter_school = '2-No') AS noncharter_schools,
    ROUND(
        100 * COUNTIF(charter_school = '1-Yes') / COUNT(*),
        1
    ) AS charter_percentage

FROM
    `my-project-7-5-391917.k12_grant_operations.nces_az_schools`

WHERE
    updated_status = '1-Open'

GROUP BY
    school_type

ORDER BY
    total_schools DESC;