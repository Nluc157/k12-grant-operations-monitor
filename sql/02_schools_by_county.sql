
-- Objective: Examine the geographic distribution of Arizona public schools.
-- Count the number of school records in each county and rank counties by school count.
-- Includes all operational statuses.

SELECT
    county,
    COUNT(*) AS school_count
FROM
    `my-project-7-5-391917.k12_grant_operations.nces_az_schools`
GROUP BY
    county
ORDER BY
    school_count DESC;