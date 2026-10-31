
-- Objective: Analyze the geographic distribution of currently open schools.
-- Filter for schools classified as open and count the records in each county.
-- Excludes inactive, new, future, and reopened school statuses.

SELECT
    county,
    COUNT(*) AS open_school_count
FROM
    `my-project-7-5-391917.k12_grant_operations.nces_az_schools`
WHERE
    updated_status = '1-Open'
GROUP BY
    county
ORDER BY
    open_school_count DESC;