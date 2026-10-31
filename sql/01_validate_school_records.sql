
-- Objective: Validate the total number of school records in the NCES dataset.
-- Compare total records with distinct school IDs to identify potential duplicates.
-- Includes all Arizona public-school records, regardless of operational status.

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT school_id) AS unique_schools
FROM
    `my-project-7-5-391917.k12_grant_operations.nces_az_schools`;