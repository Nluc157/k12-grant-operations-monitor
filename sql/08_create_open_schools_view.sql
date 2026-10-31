
-- Objective: Create a reusable analytical view of open Arizona public schools.
-- Filter to open schools and add standardized, readable school-type labels.
-- Preserve all original columns without modifying the underlying NCES table.

CREATE OR REPLACE VIEW
    `my-project-7-5-391917.k12_grant_operations.vw_nces_open_schools`
AS

SELECT
    *,

    CASE
        WHEN school_type = '1-Regular school'
            THEN 'Regular'
        WHEN school_type = '2-Special education school'
            THEN 'Special Education'
        WHEN school_type = '3-Career and Technical School'
            THEN 'Career & Technical'
        WHEN school_type = '4-Alternative Education School'
            THEN 'Alternative Education'
        ELSE school_type
    END AS school_type_label

FROM
    `my-project-7-5-391917.k12_grant_operations.nces_az_schools`

WHERE
    updated_status = '1-Open';